"""HybridRAG rag.graph_store のテスト。優先度: HybridRAG/rag。"""

from pathlib import Path

from rag.graph_store import GraphStore, Neighbor


def test_neighbor_dataclass():
    n = Neighbor(chunk_id="c1", distance=1, relation="next")
    assert n.chunk_id == "c1" and n.distance == 1


def test_graph_store_chain_and_bfs(tmp_path: Path):
    gs = GraphStore(persist_path=None)
    gs.add_chunk_node("doc::chunk-0", metadata={"chunk_index": 0})
    gs.add_chunk_node("doc::chunk-1", metadata={"chunk_index": 1})
    gs.add_chunk_node("doc::chunk-2", metadata={"chunk_index": 2})
    gs.add_bidirectional_edge(
        "doc::chunk-0",
        "doc::chunk-1",
        relation_ab="next",
        relation_ba="prev",
    )
    gs.add_bidirectional_edge(
        "doc::chunk-1",
        "doc::chunk-2",
        relation_ab="next",
        relation_ba="prev",
    )

    assert gs.has_node("doc::chunk-1")
    assert gs.has_edge("doc::chunk-0", "doc::chunk-1")
    assert gs.num_nodes() == 3
    assert gs.num_edges() == 4
    assert gs.get_node_degree("doc::chunk-1") >= 2

    nbrs = gs.neighbors_with_distance(["doc::chunk-0"], max_depth=2, limit=10)
    ids = [n.chunk_id for n in nbrs]
    assert "doc::chunk-1" in ids

    d = gs.get_min_distance_to_seeds("doc::chunk-2", ["doc::chunk-0"], max_depth=5)
    assert d == 2

    # 有向グラフの入出次数の和は 2*(n-1) を超え得るため、実装は 1.0 を上限にしない
    c = gs.get_node_centrality("doc::chunk-1")
    assert c >= 0.0


def test_graph_store_save_load_roundtrip(tmp_path: Path):
    p = tmp_path / "g.pkl"
    gs = GraphStore(persist_path=p)
    gs.add_chunk_node("a")
    gs.add_chunk_node("b")
    gs.add_edge("a", "b", relation="next")
    gs.save()

    gs2 = GraphStore(persist_path=p)
    assert gs2.has_node("a") and gs2.has_edge("a", "b")


def test_graph_store_save_failure_keeps_previous_file(tmp_path: Path, monkeypatch):
    """P-5: 書く途中で失敗しても前の graph.pkl は壊れず、一時ファイルも残らない。"""
    import rag.graph_store as graph_store_module

    p = tmp_path / "g.pkl"
    gs = GraphStore(persist_path=p)
    gs.add_chunk_node("a")
    gs.save()
    before = p.read_bytes()

    gs.add_chunk_node("b")

    def broken_dump(obj, f, protocol=None):
        f.write(b"\x80partial")
        raise OSError("disk full")

    monkeypatch.setattr(graph_store_module.pickle, "dump", broken_dump)
    try:
        gs.save()
    except OSError:
        pass
    else:
        raise AssertionError("save() should fail")
    monkeypatch.undo()

    assert p.read_bytes() == before
    assert sorted(x.name for x in tmp_path.iterdir()) == ["g.pkl"]
    gs2 = GraphStore(persist_path=p)
    assert gs2.has_node("a") and not gs2.has_node("b")


def test_graph_store_save_replaces_file_without_leftovers(tmp_path: Path):
    p = tmp_path / "sub" / "g.pkl"
    gs = GraphStore(persist_path=p)
    gs.add_chunk_node("a")
    gs.save()
    gs.add_chunk_node("b")
    gs.save()

    assert sorted(x.name for x in p.parent.iterdir()) == ["g.pkl"]
    gs2 = GraphStore(persist_path=p)
    assert gs2.has_node("a") and gs2.has_node("b")


def test_graph_store_save_retries_a_locked_replace(tmp_path: Path, monkeypatch):
    """Windows でほかのプロセスが graph.pkl を開いている間の PermissionError はやり直す。"""
    import rag.graph_store as graph_store_module

    real_replace = graph_store_module.os.replace
    calls = []

    def flaky_replace(src, dst):
        calls.append(src)
        if len(calls) < 3:
            raise PermissionError("locked")
        real_replace(src, dst)

    monkeypatch.setattr(graph_store_module.os, "replace", flaky_replace)
    monkeypatch.setattr(graph_store_module.time, "sleep", lambda _s: None)
    p = tmp_path / "g.pkl"
    gs = GraphStore(persist_path=p)
    gs.add_chunk_node("a")
    gs.save()
    monkeypatch.undo()

    assert len(calls) == 3
    assert sorted(x.name for x in tmp_path.iterdir()) == ["g.pkl"]
    assert GraphStore(persist_path=p).has_node("a")
