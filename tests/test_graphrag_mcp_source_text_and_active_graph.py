"""get_source_text の結果（M3）と set_active_graph のパスの基準（M5）のテスト。

いずれも Rust 移植の一致確認で見つかった（graph_rag/PYTHON_ISSUES.md の M3・M5）。

- M3: 根拠の文が見つからないとき、結果の debug にデータベースの絶対パスなどを入れて返していた。
- M5: ファイルがあるかを cwd からの相対で調べ、読み込みはプロジェクトルートからの相対で行っていた。
"""

import sys
from pathlib import Path

import networkx as nx
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "GraphRAG"))

import mcp_server  # noqa: E402
from graphrag.chunk_storage import ChunkStorage  # noqa: E402
from graphrag.query_engine import GraphQueryEngine  # noqa: E402


def small_graph() -> nx.DiGraph:
    g = nx.DiGraph()
    g.add_edge("alpha node", "beta node", relation="uses")
    return g


# ---- M3 ----

def test_get_source_text_without_texts_returns_no_debug_info(monkeypatch, tmp_path):
    g = small_graph()
    g.graph["graph_filepath"] = "data/graphs/m3.pkl"
    storage = ChunkStorage(db_path=str(tmp_path / "chunks.db"))
    engine = GraphQueryEngine(g, chunk_storage=storage, cache_dir=str(tmp_path / "cache"))
    monkeypatch.setattr(mcp_server, "get_query_engine", lambda graph: engine)
    monkeypatch.setattr(mcp_server, "get_graph_by_id", lambda graph_id=None: g)

    result = mcp_server.tool_fn(mcp_server.get_source_text)(node_name="alpha node")

    assert result == {"success": True, "node_name": "alpha node", "source_texts": [], "count": 0}
    assert str(tmp_path) not in repr(result)


# ---- M5 ----

class _Pipeline:
    def __init__(self):
        self.loaded = []

    def load_graph(self, path):
        self.loaded.append(Path(path))
        return small_graph()

    def get_statistics(self, graph):
        return {"node_count": graph.number_of_nodes(), "edge_count": graph.number_of_edges()}


@pytest.fixture
def project(monkeypatch, tmp_path):
    """プロジェクトルートを tmp_path/proj にし、cwd を別のフォルダにする。"""
    root = tmp_path / "proj"
    (root / "data" / "graphs").mkdir(parents=True)
    (root / "data" / "graphs" / "m5.pkl").write_bytes(b"")
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)
    pipeline = _Pipeline()
    monkeypatch.setattr(mcp_server, "PROJECT_ROOT", root)
    monkeypatch.setattr(mcp_server, "SESSION_FILE_PATH", tmp_path / "session.json")
    monkeypatch.setattr(mcp_server, "get_pipeline", lambda: pipeline)
    monkeypatch.setattr(mcp_server, "_graphs_cache", {})
    monkeypatch.setattr(mcp_server, "_graph_id_to_filepath", {})
    monkeypatch.setattr(mcp_server, "_query_engines", {})
    monkeypatch.setattr(mcp_server, "_active_graph_id", None)
    return root, elsewhere, pipeline


def test_set_active_graph_finds_a_file_relative_to_the_project_root(project):
    root, _, pipeline = project

    result = mcp_server.tool_fn(mcp_server.set_active_graph)(graph_id_or_filepath="data/graphs/m5.pkl")

    assert result["success"] is True and result["active_graph"] == "m5"
    assert pipeline.loaded == [(root / "data" / "graphs" / "m5.pkl").resolve()]


def test_set_active_graph_ignores_a_file_relative_to_the_cwd(project):
    _, elsewhere, pipeline = project
    (elsewhere / "only_here.pkl").write_bytes(b"")

    result = mcp_server.tool_fn(mcp_server.set_active_graph)(graph_id_or_filepath="only_here.pkl")

    assert result["success"] is False and "見つかりません" in result["error"]
    assert pipeline.loaded == []


def test_set_active_graph_rejects_a_file_outside_the_project(project):
    _, elsewhere, pipeline = project
    outside = elsewhere / "outside.pkl"
    outside.write_bytes(b"")

    result = mcp_server.tool_fn(mcp_server.set_active_graph)(graph_id_or_filepath=str(outside))

    assert result["success"] is False
    assert pipeline.loaded == []
