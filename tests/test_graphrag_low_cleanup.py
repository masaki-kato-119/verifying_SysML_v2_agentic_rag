"""小さな整理（L1・L2・L3）のテスト。

いずれも Rust 移植の一致確認で見つかった（graph_rag/PYTHON_ISSUES.md の L1・L2・L3）。

- L1: ノードの点数を 1 つ出すたびに全ノードの次数を数えていた（全体で O(N²)）。
- L2: cwd からの相対パスで graph_id を作ると、保存したときと違う ID になった。
- L3: validate_sysml_model が無いモードを勧める、explain_concept の未知の detail_level が
  テンプレートでは technical になる、search_graph の自動展開が use_cache を無視する、
  使われない部品をエンジンが作る。
"""

import hashlib
import sys
from pathlib import Path

import networkx as nx

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "GraphRAG"))

import mcp_server  # noqa: E402
from graphrag.chunk_storage import ChunkStorage  # noqa: E402
from graphrag.node_summarizer import NodeSummarizer  # noqa: E402
from graphrag.query_engine import GraphQueryEngine  # noqa: E402

from graphrag import chunk_storage as chunk_storage_module  # noqa: E402


def engine(g, tmp_path):
    return GraphQueryEngine(g, chunk_storage=ChunkStorage(db_path=str(tmp_path / "chunks.db")),
                            cache_dir=str(tmp_path / "cache"))


# ---- L1 ----

class CountingGraph(nx.DiGraph):
    degree_reads = 0

    @property
    def degree(self):
        type(self).degree_reads += 1
        return super().degree


def test_node_score_counts_the_max_degree_once(tmp_path):
    g = CountingGraph()
    for i in range(30):
        g.add_edge("hub", f"node {i}")
    qe = engine(g, tmp_path)

    expected = [0.2 + (4 / len(f"node {i}")) * 0.3 + (1 / 30) * 0.2 for i in range(30)]
    CountingGraph.degree_reads = 0
    scores = [qe._calculate_node_score(f"node {i}", "node", "partial") for i in range(30)]

    assert scores == expected
    assert CountingGraph.degree_reads == 30 + 1  # ノードごとに 1 回と、最大の次数の 1 回


# ---- L2 ----

def test_graph_id_does_not_depend_on_the_cwd(monkeypatch, tmp_path):
    root = tmp_path / "proj"
    (root / "data" / "graphs").mkdir(parents=True)
    (root / "data" / "graphs" / "x.pkl").write_bytes(b"")
    (root / "sub").mkdir()
    monkeypatch.setattr(chunk_storage_module, "PROJECT_ROOT", root.resolve())
    storage = ChunkStorage(db_path=str(tmp_path / "chunks.db"))
    expected = hashlib.md5(b"data/graphs/x.pkl").hexdigest()

    monkeypatch.chdir(root / "data")
    assert storage.get_graph_id("graphs/x.pkl") == expected  # cwd からの相対
    assert storage.get_graph_id(str(root / "data" / "graphs" / "x.pkl")) == expected

    monkeypatch.chdir(root / "sub")
    assert storage.get_graph_id("data/graphs/x.pkl") == expected  # プロジェクトルートからの相対
    assert storage.get_graph_id("data/graphs/missing.pkl") == hashlib.md5(b"data/graphs/missing.pkl").hexdigest()


# ---- L3 ----

def test_validate_sysml_model_does_not_suggest_a_mode_that_does_not_exist():
    result = mcp_server.tool_fn(mcp_server.validate_sysml_model)(sysml_model_text="part def {")

    assert result["success"] is False
    assert "strict_mode" not in result["recommendation"]


def test_unknown_detail_level_is_treated_as_overview():
    g = nx.DiGraph()
    g.add_edge("port usage", "port definition")
    summarizer = NodeSummarizer(g)
    chunks = ["A port usage is a usage of a port definition in a part. It has a direction."]
    related = {"nodes": ["port definition"]}

    unknown = summarizer._generate_summary_simple("port usage", chunks, related, "unknown")

    assert unknown == summarizer._generate_summary_simple("port usage", chunks, related, "overview")


def test_auto_expansion_passes_use_cache(tmp_path, monkeypatch):
    g = nx.DiGraph()
    g.add_edge("port usage", "port definition")
    qe = engine(g, tmp_path)
    seen = []

    def fake_query_graph(query, **kwargs):
        seen.append(kwargs.get("use_cache", True))
        return {"query": query}

    monkeypatch.setattr(qe, "query_graph", fake_query_graph)
    qe.search_with_auto_expansion("port usage", use_cache=False)
    qe.search_with_auto_expansion("zzz unknown", use_cache=False)

    assert seen == [False, False]


def test_search_graph_passes_use_cache_to_auto_expansion(monkeypatch):
    seen = {}

    class _Engine:
        def search_with_auto_expansion(self, **kwargs):
            seen.update(kwargs)
            return {}

    monkeypatch.setattr(mcp_server, "get_graph_by_id", lambda graph_id=None: nx.DiGraph())
    monkeypatch.setattr(mcp_server, "get_query_engine", lambda graph: _Engine())

    result = mcp_server.tool_fn(mcp_server.search_graph)(query="port", auto_expand_query=True, use_cache=False)

    assert result["success"] is True
    assert seen["use_cache"] is False


def test_engine_does_not_build_unused_parts(tmp_path):
    qe = engine(nx.DiGraph([("a", "b")]), tmp_path)

    for name in ("evidence_extractor", "parallel_processor", "signage_adjuster"):
        assert not hasattr(qe, name)
