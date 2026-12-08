"""削除で FTS5 の転置索引からも消すことのテスト（HybridRAG の M1）。

chunks_fts は中身を持たない（content=''）FTS5 テーブルで、chunks との間にトリガーが無い。
以前の delete_by_chunk_ids は chunks からだけ消していたので、消した文書の語が FTS に残り、
bm25 の統計（文書数・平均の長さ）にも入っていた。
"""

from rag.metadata_store import MetadataStore


def _rec(i: int, file_path: str, text: str) -> dict:
    return {
        "chunk_id": f"{file_path}::chunk-{i}",
        "file_name": file_path.rsplit("/", 1)[-1],
        "file_path": file_path,
        "file_type": "md",
        "chunk_text": text,
        "chunk_index": i,
        "page_number": None,
    }


KEEP = [
    _rec(0, "/a.md", "port definition and interface usage"),
    _rec(1, "/a.md", "requirement satisfied by the vehicle port"),
]
GONE = [
    _rec(0, "/b.md", "port port port and many other long words about the deleted document body"),
    _rec(1, "/b.md", "another deleted chunk mentioning port"),
]


def _bm25(store: MetadataStore, query: str) -> list:
    return [(m.chunk_id, m.bm25_score) for m in store.semantic_search(query, limit=10)]


def test_delete_removes_rows_from_fts(tmp_path):
    s = MetadataStore(db_path=tmp_path / "sqlite.db")
    s.bulk_insert_chunks(KEEP + GONE)
    assert s.fts_row_count() == 4

    s.delete_by_chunk_ids([r["chunk_id"] for r in GONE])

    assert s.fts_row_count() == 2


def test_bm25_after_delete_equals_a_store_that_never_had_the_document(tmp_path):
    deleted = MetadataStore(db_path=tmp_path / "deleted.db")
    deleted.bulk_insert_chunks(KEEP + GONE)
    deleted.delete_by_chunk_ids([r["chunk_id"] for r in GONE])

    fresh = MetadataStore(db_path=tmp_path / "fresh.db")
    fresh.bulk_insert_chunks(KEEP)

    assert _bm25(deleted, "port") == _bm25(fresh, "port")
    assert _bm25(deleted, "deleted") == []


def test_rebuild_fts_drops_rows_left_by_the_old_delete(tmp_path):
    s = MetadataStore(db_path=tmp_path / "sqlite.db")
    s.bulk_insert_chunks(KEEP + GONE)
    # 以前の delete_by_chunk_ids と同じく chunks からだけ消して、残った FTS の行を作る
    s._conn.execute("DELETE FROM chunks WHERE file_path = '/b.md'")
    s._conn.commit()
    assert s.fts_row_count() == 4

    report = s.rebuild_fts()

    assert report == {"fts_rows_before": 4, "fts_rows_after": 2, "chunks": 2}
    fresh = MetadataStore(db_path=tmp_path / "fresh.db")
    fresh.bulk_insert_chunks(KEEP)
    assert _bm25(s, "port") == _bm25(fresh, "port")
    # 作り直しても全文検索は今の chunks を返す
    s.bulk_insert_chunks([_rec(2, "/a.md", "newly added port text")])
    assert s.fts_row_count() == 3
