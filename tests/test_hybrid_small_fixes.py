"""HybridRAG の小さな修正のテスト（PYTHON_ISSUES.md の M3・L1・L2）。

- M3: キャッシュに当たった検索のメトリクスに、use_evidence_extraction と、当たったことの印
  （時間の内訳の ``cache_hit``）が入らず、当たらなかった検索と区別できなかった。
- L1: 全文検索が LIKE に切り替わるとき、% と _ をエスケープせず（"50%" が "500" に一致）、
  切り替えたことも黙っていた。
- L2: LLM や JSON のエンティティの id が数だと数のノードを作り、対になっていないサロゲートを含む
  チャンクは SQLite に書けずに索引が失敗した。
"""

import json
import logging
import sqlite3
from pathlib import Path

import pytest
from rag import indexer
from rag.cache import SearchCache
from rag.graph_store import GraphStore
from rag.metadata_store import MetadataStore
from rag.metrics_collector import MetricsCollector
from rag.search import RAGSearcher
from rag.vector_store import VectorRecord


def _rec(i: int, text: str, file_path: str = "/docs/a.md") -> dict:
    return {
        "chunk_id": f"{file_path}::chunk-{i}",
        "file_name": Path(file_path).name,
        "file_path": file_path,
        "file_type": "md",
        "chunk_text": text,
        "chunk_index": i,
        "page_number": None,
    }


class _FakeVectorStore:
    def __init__(self, records):
        self.records = records

    def search(self, *, query_text, top_k=10, where=None):
        return [
            VectorRecord(id=r["chunk_id"], text=r["chunk_text"], metadata={"file_path": r["file_path"]}, distance=0.1 * (i + 1))
            for i, r in enumerate(self.records[:top_k])
        ]


# ---- M3 ----


def test_cache_hit_metrics_carry_the_same_arguments_and_the_hit_mark(tmp_path):
    records = [_rec(i, f"system engineering chunk {i}") for i in range(3)]
    ms = MetadataStore(db_path=tmp_path / "sqlite.db")
    ms.bulk_insert_chunks(records)
    metrics_db = tmp_path / "metrics.db"
    s = RAGSearcher(
        vector_store=_FakeVectorStore(records),
        metadata_store=ms,
        search_cache=SearchCache(max_size=10, persist_path=None),
        metrics_collector=MetricsCollector(db_path=metrics_db),
    )

    s.search_hybrid("system", top_k_vector=3, limit_meta=3, use_evidence_extraction=True)
    s.search_hybrid("system", top_k_vector=3, limit_meta=3, use_evidence_extraction=True)

    conn = sqlite3.connect(str(metrics_db))
    rows = conn.execute("SELECT use_evidence_extraction, timing_breakdown FROM search_metrics ORDER BY id").fetchall()
    conn.close()
    assert len(rows) == 2
    miss, hit = rows
    assert miss[0] == 1 and hit[0] == 1  # 以前は当たったほうが 0 だった
    assert json.loads(hit[1])["cache_hit"] is True  # 以前は NULL だった
    assert "cache_hit" not in json.loads(miss[1])


# ---- L1 ----


def test_like_fallback_treats_percent_and_underscore_literally(tmp_path):
    s = MetadataStore(db_path=tmp_path / "sqlite.db")
    s.bulk_insert_chunks([_rec(0, "500 items in stock"), _rec(1, "axb value"), _rec(2, "rate is 50% here")])

    assert [m.chunk_id for m in s.semantic_search("50%", limit=10)] == ["/docs/a.md::chunk-2"]
    assert s.semantic_search("a_b", limit=10) == []  # 以前は "axb" に一致した


def test_like_fallback_is_logged(tmp_path, caplog):
    s = MetadataStore(db_path=tmp_path / "sqlite.db")
    s.bulk_insert_chunks([_rec(0, "a-b c:d (x) text")])
    with caplog.at_level(logging.INFO, logger="rag.metadata_store"):
        s.semantic_search("a-b c:d (x)", limit=10)  # FTS5 の構文エラーになる
        s.semantic_search("zzzz_no_match", limit=10)  # FTS では 0 件
    events = [r.getMessage() for r in caplog.records]
    assert "semantic_search.fts_syntax_error_fallback_like" in events
    assert "semantic_search.fts_no_hits_fallback_like" in events


# ---- L2 ----


class _NoEmbedVectorStore:
    def register_texts(self, *, document_id, texts, base_metadata, per_chunk_metadata):
        return [f"{document_id}::chunk-{i}" for i in range(len(texts))]

    def delete(self, ids):
        pass


def test_numeric_entity_ids_become_strings(tmp_path):
    doc = tmp_path / "doc.md"
    doc.write_text("# T\n\nbody\n", encoding="utf-8")
    entities = tmp_path / "entities.json"
    entities.write_text(
        json.dumps({"constraints": [{"id": 1, "name": "c"}], "terms": [{"id": 2.5, "term": "t"}]}), encoding="utf-8"
    )
    gs = GraphStore(persist_path=None)

    indexer.index_document(
        doc,
        vector_store=_NoEmbedVectorStore(),
        metadata_store=MetadataStore(db_path=tmp_path / "sqlite.db"),
        graph_store=gs,
        entities_json_path=entities,
    )

    assert gs.has_node("1") and gs.has_node("2.5")
    assert not gs.has_node(1)


def test_entity_id_rejects_non_numbers():
    with pytest.raises(TypeError, match="NoneType"):
        indexer._entity_id({"id": None})
    with pytest.raises(TypeError, match="bool"):
        indexer._entity_id({"id": True})
    with pytest.raises(KeyError):
        indexer._entity_id({})


def test_lone_surrogates_are_replaced_before_storing(tmp_path, monkeypatch):
    doc = tmp_path / "doc.pdf"
    doc.write_bytes(b"%PDF-1.4\n")
    monkeypatch.setattr(
        indexer, "load_and_chunk_with_metadata", lambda path: (["text with \ud800 lone surrogate"], [1], [{}])
    )
    ms = MetadataStore(db_path=tmp_path / "sqlite.db")

    indexer.index_document(doc, vector_store=_NoEmbedVectorStore(), metadata_store=ms)  # 以前は UnicodeEncodeError

    chunks = ms.meta_search(file_path=str(doc.resolve()), limit=10)
    assert [c.chunk_text for c in chunks] == ["text with � lone surrogate"]
