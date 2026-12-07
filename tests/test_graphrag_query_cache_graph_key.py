"""query_graph の結果キャッシュのキーにグラフを含めることのテスト。優先度: GraphRAG。

キャッシュファイル（cache_dir/query_cache.json）は全グラフで共有される。以前はキーが
クエリと検索の引数だけだったため、グラフを 2 つ以上登録すると、graph_id を変えても
先に検索したグラフの結果が返っていた。グラフを作り直した後も古い結果が返り続けていた。
Rust 移植の一致確認で見つかった（graph_rag/PYTHON_ISSUES.md の H1）。
"""

import os

import networkx as nx
import pytest
from graphrag.chunk_storage import ChunkStorage
from graphrag.query_engine import GraphQueryEngine


def make_graph(node: str, filepath: str) -> nx.DiGraph:
    g = nx.DiGraph()
    g.add_edge(node, "definition", relation="is-a")
    g.graph["graph_filepath"] = filepath
    return g


@pytest.fixture
def storage(tmp_path):
    return ChunkStorage(db_path=str(tmp_path / "chunks.db"))


def engine(graph, storage, cache_dir):
    return GraphQueryEngine(graph, chunk_storage=storage, cache_dir=str(cache_dir))


def test_same_query_on_another_graph_does_not_return_the_first_graphs_result(tmp_path, storage):
    cache_dir = tmp_path / "cache"
    graph_a = make_graph("part definition", "data/graphs/a.pkl")
    graph_b = make_graph("port usage", "data/graphs/b.pkl")

    result_a = engine(graph_a, storage, cache_dir).query_graph("part definition")
    assert "part definition" in result_a["matched_nodes"]

    result_b = engine(graph_b, storage, cache_dir).query_graph("part definition")

    assert "part definition" not in result_b["matched_nodes"]
    assert set(result_b["related_nodes"]) <= set(graph_b.nodes())


def test_same_graph_hits_the_cache(tmp_path, storage):
    cache_dir = tmp_path / "cache"
    graph = make_graph("part definition", "data/graphs/a.pkl")

    first = engine(graph, storage, cache_dir).query_graph("part definition")
    # 別のエンジン（MCP のサーバーはツールの呼び出しごとに作り直す）でもキャッシュに当たる
    second_engine = engine(graph, storage, cache_dir)
    second_engine.query_learner.record_query = lambda **kwargs: pytest.fail("cache miss: query was recomputed")

    assert second_engine.query_graph("part definition") == first


def test_rebuilt_graph_file_does_not_hit_the_old_entry(tmp_path, storage):
    cache_dir = tmp_path / "cache"
    graph = make_graph("part definition", "data/graphs/a.pkl")

    old = engine(graph, storage, cache_dir)
    old.graph_version = 1
    old.query_graph("part definition")

    # グラフファイルを作り直した後（更新時刻が変わった）のエンジン
    graph.add_edge("part definition", "part usage", relation="defines")
    new = engine(graph, storage, cache_dir)
    new.graph_version = 2
    result = new.query_graph("part definition", explore_depth=1)

    assert "part usage" in result["related_nodes"]


def test_cache_key_contains_graph_id_and_version(tmp_path, storage):
    graph = make_graph("part definition", "data/graphs/a.pkl")
    qe = engine(graph, storage, tmp_path / "cache")

    params = qe._query_cache_key_params(max_nodes=10)

    assert params["max_nodes"] == 10
    assert params["graph_id"] == qe.graph_id is not None
    assert "graph_version" in params


def test_graph_file_version_follows_the_file_modification_time(tmp_path):
    path = tmp_path / "g.pkl"
    path.write_bytes(b"x")
    os.utime(path, ns=(1_000_000_000, 1_000_000_000))
    v1 = GraphQueryEngine._graph_file_version(str(path))
    os.utime(path, ns=(2_000_000_000, 2_000_000_000))
    v2 = GraphQueryEngine._graph_file_version(str(path))

    assert v1 == 1_000_000_000
    assert v2 == 2_000_000_000
    assert GraphQueryEngine._graph_file_version(str(tmp_path / "missing.pkl")) is None
    assert GraphQueryEngine._graph_file_version(None) is None
