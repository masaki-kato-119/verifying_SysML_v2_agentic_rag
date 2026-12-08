"""ベクトルを黙って失う 2 つの道を塞いだことのテスト（HybridRAG の H2・H3）。

- H2: 同じファイルをもう一度 ``index_document`` すると、埋め込みを作り直した後に SQLite の chunk_id の
  重複で失敗し、ロールバックが 1 回目に登録したベクトルを消していた。
- H3: Chroma のエラーの文面に ``hnsw``・``compaction``（検索と削除では ``index`` も）があると、既定で
  ``chroma.db`` を丸ごと消して作り直し、黙って続けていた。
"""

import shutil
from pathlib import Path

import pytest
from rag import indexer
from rag import vector_store as vs
from rag.metadata_store import MetadataStore

# ---- H2 ----


class _RecordingVectorStore:
    """登録と削除を記録するベクトルストア（埋め込みを作らない）。"""

    def __init__(self):
        self.ids = set()
        self.register_calls = 0
        self.deleted = []

    def register_texts(self, *, document_id, texts, base_metadata, per_chunk_metadata):
        self.register_calls += 1
        ids = [f"{document_id}::chunk-{i}" for i in range(len(texts))]
        self.ids.update(ids)
        return ids

    def delete(self, ids):
        ids = list(ids)
        self.deleted.extend(ids)
        self.ids.difference_update(ids)


def test_second_index_of_the_same_file_is_refused_before_embedding(tmp_path):
    doc = tmp_path / "doc.md"
    doc.write_text("# Title\n\nsome text about ports\n", encoding="utf-8")
    vstore = _RecordingVectorStore()
    mstore = MetadataStore(db_path=tmp_path / "sqlite.db")

    first = indexer.index_document(doc, vector_store=vstore, metadata_store=mstore)
    assert first["num_chunks"] >= 1
    ids_after_first = set(vstore.ids)

    with pytest.raises(ValueError, match="既に索引にあるファイルです.*update_document"):
        indexer.index_document(doc, vector_store=vstore, metadata_store=mstore)

    # 以前は埋め込みを作り直し、ロールバックで 1 回目のベクトルを消していた
    assert vstore.register_calls == 1
    assert vstore.deleted == []
    assert vstore.ids == ids_after_first
    assert len(mstore.meta_search(file_path=str(doc.resolve()), limit=100)) == first["num_chunks"]


def test_index_after_delete_is_allowed(tmp_path):
    doc = tmp_path / "doc.md"
    doc.write_text("# Title\n\nsome text\n", encoding="utf-8")
    vstore = _RecordingVectorStore()
    mstore = MetadataStore(db_path=tmp_path / "sqlite.db")

    indexer.index_document(doc, vector_store=vstore, metadata_store=mstore)
    chunk_ids = [c.chunk_id for c in mstore.meta_search(file_path=str(doc.resolve()), limit=100)]
    mstore.delete_by_chunk_ids(chunk_ids)
    vstore.delete(chunk_ids)

    again = indexer.index_document(doc, vector_store=vstore, metadata_store=mstore)
    assert again["num_chunks"] == len(chunk_ids)


# ---- H3 ----


class _BrokenCollection:
    """query・delete・add で決まったエラーを出すコレクション。"""

    def __init__(self, message):
        self.message = message

    def _fail(self, *args, **kwargs):
        raise vs.InternalError(self.message)

    query = delete = add = _fail


@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.setattr(vs.embedding, "embed_texts", lambda texts: [[0.0, 1.0] for _ in texts])
    persist = tmp_path / "chroma.db"
    s = vs.VectorStoreAPI(persist_directory=str(persist))
    marker = persist / "keep.txt"
    marker.write_text("x", encoding="utf-8")
    yield s, marker
    shutil.rmtree(persist, ignore_errors=True)


@pytest.mark.parametrize("op", ["search", "delete", "add"])
def test_corruption_error_does_not_reset_by_default(store, monkeypatch, op):
    s, marker = store
    monkeypatch.delenv("RAG_CHROMA_AUTO_RESET_ON_ERROR", raising=False)
    s._collection = _BrokenCollection("Error loading hnsw index")

    with pytest.raises(vs.InternalError):
        _run(s, op)

    assert marker.exists(), "既定では永続領域を消さない"


@pytest.mark.parametrize("op", ["search", "delete", "add"])
def test_enabled_reset_raises_instead_of_continuing(store, monkeypatch, op):
    s, marker = store
    monkeypatch.setenv("RAG_CHROMA_AUTO_RESET_ON_ERROR", "1")
    s._collection = _BrokenCollection("Error loading hnsw index")

    with pytest.raises(vs.ChromaStorageResetError, match="全文書を索引し直して"):
        _run(s, op)

    assert not marker.exists(), "有効にしたときは作り直す"


def test_enabled_reset_ignores_errors_that_only_mention_index(store, monkeypatch):
    s, marker = store
    monkeypatch.setenv("RAG_CHROMA_AUTO_RESET_ON_ERROR", "1")
    s._collection = _BrokenCollection("list index out of range")

    with pytest.raises(vs.InternalError):
        _run(s, "search")

    assert marker.exists()


def _run(s: vs.VectorStoreAPI, op: str) -> None:
    if op == "search":
        s.search("q", top_k=1)
    elif op == "delete":
        s.delete(["a::chunk-0"])
    else:
        s.register_texts(document_id=str(Path("a").resolve()), texts=["t"])
