"""GraphRAG graphrag.chunk_storage の最小結合テスト。優先度: GraphRAG。"""

from graphrag.chunk_storage import ChunkStorage


def test_chunk_storage_register_save_get(tmp_path):
    db = tmp_path / "chunks.db"
    cs = ChunkStorage(str(db))
    path = "data/graphs/sample.pkl"
    gid = cs.register_graph(path, document_name="sample", node_count=2, edge_count=1)
    assert gid == cs.get_graph_id(path)

    cs.save_chunks(gid, {"c0": "chunk body", "c1": "other"})
    chunks = cs.get_chunks(gid)
    assert chunks["c0"] == "chunk body"
    assert len(chunks) == 2

    cs.save_node_chunks(gid, {"n1": ["c0"], "n2": ["c1"]})
    assert set(cs.get_node_chunks(gid, "n1")) == {"c0"}

    cs.save_edge_chunks(gid, {("n1", "n2"): ["c0"]})
    assert cs.get_edge_chunks(gid, "n1", "n2") == ["c0"]

    cs.delete_graph(gid)
    assert cs.get_chunks(gid) == {}


def test_get_chunks_with_an_empty_list_returns_nothing(tmp_path):
    """空のリストは「無し」。None だけが「全部」（graph_rag の PYTHON_ISSUES.md の P-1。
    以前は chunk_ids[:0] が全チャンクを返していた）。"""
    cs = ChunkStorage(str(tmp_path / "chunks.db"))
    gid = cs.register_graph("data/graphs/sample.pkl", document_name="sample", node_count=1, edge_count=0)
    cs.save_chunks(gid, {"c0": "zero", "c1": "one"})

    assert cs.get_chunks(gid, []) == {}
    assert cs.get_chunks(gid, ["c0", "c1"][:0]) == {}
    assert cs.get_chunks(gid, ["c1"]) == {"c1": "one"}
    assert len(cs.get_chunks(gid)) == 2
