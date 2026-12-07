"""検索の結果が PYTHONHASHSEED（起動ごとに変わる set の反復の順）に左右されないことのテスト。

以前は検索の多くの場所で set の反復の順が結果に出ていた。MCP のクライアントはサーバーを種なしで
起動するので、同じ質問に起動ごとに違う並び・点数・ノードを返していた（Rust 移植の一致確認で
見つかった。graph_rag/PYTHON_ISSUES.md の H3）。ここでは同じ検索を種 0 と 1 の別プロセスで流し、
結果がまったく同じになることを確かめる。
"""

import json
import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

SCRIPT = r'''
import json, sys
sys.path.insert(0, sys.argv[1])
import networkx as nx
from graphrag.chunk_storage import ChunkStorage
from graphrag.query_engine import GraphQueryEngine
from graphrag.node_signage import NodeSignageManager

work = sys.argv[2]
g = nx.DiGraph()
names = ["part definition", "part usage", "port definition", "port usage", "item definition",
         "item usage", "action definition", "action usage", "interface", "connection", "requirement",
         "constraint", "attribute usage", "attribute definition", "view usage", "case definition"]
for n in names:
    g.add_node(n, type="ENTITY")
hub = ["definition", "usage", "feature"]
for i, n in enumerate(names):
    g.add_edge(n, hub[i % 3], relation="is-a")
    g.add_edge(hub[(i + 1) % 3], n, relation="uses")
g.add_edge("part usage", "port usage", relation="defines")
g.add_edge("port usage", "interface", relation="uses")
g.add_edge("requirement", "constraint", relation="satisfies")
g.graph["graph_filepath"] = "data/graphs/determinism.pkl"

storage = ChunkStorage(db_path=work + "/chunks.db")
out = {}
qe = GraphQueryEngine(g, chunk_storage=storage, cache_dir=work + "/cache", enable_query_cache=False)
for q in ["part definition", "usage", "port", "definition usage feature", "interface connection"]:
    out["query_graph " + q] = qe.query_graph(q, use_cache=False)
    out["context " + q] = qe.get_context_for_query(q)
    out["expand " + q] = qe.expand_query_enhanced(q)
    out["entry " + q] = qe.entry_finder.find_entry_points(q, max_entries=5)
    out["keyword " + q] = qe.search_nodes(q, max_results=10)
for n in ["usage", "definition", "part usage", "port usage"]:
    out["explore " + n] = qe.explore_graph(n, depth=2, max_nodes=50)
    out["related " + n] = qe.get_related_nodes(n)
    out["signage " + n] = NodeSignageManager(g).get_signage(n)
out["bridges"] = qe._get_semantic_path_finder()._infer_bridge_concepts_simple("part usage", "interface")
out["bridges2"] = qe._get_semantic_path_finder()._infer_bridge_concepts_simple("usage", "definition")
print(json.dumps(out, ensure_ascii=False, sort_keys=False, default=str))
'''


def run_with_seed(seed: str, tmp_path: Path) -> str:
    work = tmp_path / f"seed{seed}"
    work.mkdir()
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
    env["PYTHONHASHSEED"] = seed
    env["PYTHONIOENCODING"] = "utf-8"
    env["OPENAI_API_KEY"] = ""
    env["USERPROFILE"] = str(work)
    env["HOME"] = str(work)
    r = subprocess.run(
        [sys.executable, "-c", SCRIPT, str(REPO_ROOT / "GraphRAG"), str(work)],
        capture_output=True, text=True, encoding="utf-8", env=env, timeout=600,
    )
    assert r.returncode == 0, r.stderr[-2000:]
    return r.stdout


def test_search_results_do_not_depend_on_pythonhashseed(tmp_path):
    out0 = run_with_seed("0", tmp_path)
    out1 = run_with_seed("1", tmp_path)

    a, b = json.loads(out0), json.loads(out1)
    differing = [k for k in a if a[k] != b.get(k)]
    assert not differing, f"results differ between PYTHONHASHSEED=0 and 1: {differing}"
    assert out0 == out1
