"""検索のエンジンの使い回し（M2）、クエリの学習の履歴（M1）、学習のファイルの置き場所（M4）のテスト。

いずれも Rust 移植の一致確認で見つかった（graph_rag/PYTHON_ISSUES.md の M1・M2・M4）。

- M2: get_query_engine はツールの呼び出しごとにエンジンを作り直していた。グラフごとに 1 つを使い回す。
- M1: QueryPatternLearner は履歴を読む処理が return の後にあって呼ばれず、毎回空から始めていた。
- M4: get_source_text などは cache_dir なしでエンジンを作り、学習のファイルをホームに書いていた。
"""

import sys
from pathlib import Path

import networkx as nx
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "GraphRAG"))

import mcp_server  # noqa: E402
from graphrag.chunk_storage import ChunkStorage  # noqa: E402
from graphrag.learning_adaptation import QueryPatternLearner  # noqa: E402
from graphrag.query_engine import GraphQueryEngine  # noqa: E402


def small_graph() -> nx.DiGraph:
    g = nx.DiGraph()
    g.add_edge("alpha node", "beta node", relation="uses")
    return g


# ---- M1 ----

def test_query_pattern_learner_reads_previous_history(tmp_path):
    history = tmp_path / "query_patterns.json"
    first = QueryPatternLearner(history_file=str(history))
    first.record_query("Port Usage", ["port"], ["port usage"], True, 0.1)
    first.record_query("port usage", ["port usage"], ["port usage"], True, 0.2)

    second = QueryPatternLearner(history_file=str(history))

    assert second.query_patterns["port usage"]["count"] == 2
    suggestions = second.get_query_suggestions("port usage")
    assert suggestions["suggested_nodes"] == ["port usage"]
    # 記録を足しても前の分は消えない
    second.record_query("other", [], [], False, 0.1)
    assert set(QueryPatternLearner(history_file=str(history)).query_patterns) == {"port usage", "other"}


# ---- M2 ----

@pytest.fixture
def engine_registry(monkeypatch):
    """mcp_server のエンジンの表とグラフのキャッシュを、テストの間だけ空の別物にする。"""
    monkeypatch.setattr(mcp_server, "_query_engines", {})
    monkeypatch.setattr(mcp_server, "_graphs_cache", {})
    return mcp_server


def test_get_query_engine_reuses_one_engine_per_graph(engine_registry, monkeypatch, tmp_path):
    created = []

    class _Pipeline:
        chunk_storage = ChunkStorage(db_path=str(tmp_path / "chunks.db"))

    monkeypatch.setattr(mcp_server, "get_pipeline", lambda: _Pipeline())
    monkeypatch.setattr(mcp_server, "CACHE_DIR", tmp_path / "cache")
    real_engine = mcp_server.GraphQueryEngine

    def _counting_engine(*args, **kwargs):
        created.append(1)
        return real_engine(*args, **kwargs)

    monkeypatch.setattr(mcp_server, "GraphQueryEngine", _counting_engine)
    g = small_graph()
    mcp_server._graphs_cache["g"] = g

    first = mcp_server.get_query_engine(g)
    second = mcp_server.get_query_engine(g)

    assert first is second
    assert len(created) == 1

    # グラフを読み直したら（キャッシュの中身が別のオブジェクトになったら）作り直す
    g2 = small_graph()
    mcp_server._graphs_cache["g"] = g2
    mcp_server._drop_unused_query_engines()
    assert id(g) not in mcp_server._query_engines
    third = mcp_server.get_query_engine(g2)
    assert third is not first
    assert len(created) == 2


# ---- M4 ----

def test_tools_use_the_shared_engine_and_do_not_write_to_home(engine_registry, monkeypatch, tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.setenv("HOME", str(home))
    g = small_graph()
    storage = ChunkStorage(db_path=str(tmp_path / "chunks.db"))
    engine = GraphQueryEngine(g, chunk_storage=storage, cache_dir=str(tmp_path / "cache"))
    calls = []

    class _Pipeline:
        chunk_storage = storage

    def _shared_engine(graph):
        calls.append(graph)
        return engine

    monkeypatch.setattr(mcp_server, "get_pipeline", lambda: _Pipeline())
    monkeypatch.setattr(mcp_server, "get_query_engine", _shared_engine)
    monkeypatch.setattr(mcp_server, "get_graph_by_id", lambda graph_id=None: g)

    tool = mcp_server.tool_fn
    assert tool(mcp_server.get_source_text)(node_name="alpha node")["success"] is True
    assert tool(mcp_server.get_edge_source_text)(source="alpha node", target="beta node")["success"] is True
    assert tool(mcp_server.search_graph_workflow)(keyword="alpha")["success"] is True
    assert tool(mcp_server.query_multiple_graphs)(query="alpha", graph_ids=["x"])["success"] is True

    assert len(calls) == 4 and all(c is g for c in calls)
    assert not (home / ".graphrag").exists()


# ---- M2 で表に出た問題: キャッシュがオブジェクトをそのまま渡していた ----

def test_cached_query_result_is_not_changed_by_callers(tmp_path):
    """呼び出し側（search_graph の mode、自動展開の expansion_used など）が結果に書き足しても、
    次にキャッシュに当たったときの結果は変わらない。エンジンを使い回すと、以前はメモリの
    キャッシュに同じオブジェクトが残り、書き足しが次の応答に付いてきた。
    """
    g = small_graph()
    g.graph["graph_filepath"] = "data/graphs/reuse.pkl"
    qe = GraphQueryEngine(g, chunk_storage=ChunkStorage(db_path=str(tmp_path / "chunks.db")),
                          cache_dir=str(tmp_path / "cache"))

    first = qe.query_graph("alpha node")
    first["mode"] = "query"
    first["expansion_used"] = True
    second = qe.query_graph("alpha node")

    assert "mode" not in second and "expansion_used" not in second
    second["mode"] = "changed"
    assert "mode" not in qe.query_graph("alpha node")

