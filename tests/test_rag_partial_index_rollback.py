"""索引の作成・更新の途中の失敗で、古いベクトルが残ったり文書が消えたりしないこと
（Rust の移植の hybrid_rag/PYTHON_ISSUES.md の P-3・P-4）。

- P-3: 束ごとに埋め込んで登録していたので、k 番目の束の埋め込みが失敗すると、それより前の束の
  ベクトルが残った。やり直すと、Chroma の add が同じ ID を黙って飛ばし、古いベクトルが残った。
- P-4: update_document は文書を消してから索引し直したので、埋め込みが失敗すると文書が消えた。
"""

import shutil

import pytest
from rag import indexer
from rag import vector_store as vs
from rag.metadata_store import MetadataStore

DOC_ID = "C:/docs/a.md"


@pytest.fixture
def store(tmp_path):
    persist = tmp_path / "chroma.db"
    s = vs.VectorStoreAPI(persist_directory=str(persist))
    yield s
    shutil.rmtree(persist, ignore_errors=True)


def _fake_embeddings(monkeypatch, fail_on_call=None):
    calls = []

    def embed_texts(texts):
        calls.append(list(texts))
        if fail_on_call is not None and len(calls) == fail_on_call:
            raise RuntimeError("embedding failed")
        return [[float(len(t)), 1.0] for t in texts]

    monkeypatch.setattr(vs.embedding, "embed_texts", embed_texts)
    return calls


def test_embedding_failure_in_a_later_batch_registers_nothing(store, monkeypatch):
    calls = _fake_embeddings(monkeypatch, fail_on_call=2)
    texts = [f"text {i}" for i in range(40)]  # 32 件と 8 件の 2 つの束

    with pytest.raises(RuntimeError, match="embedding failed"):
        store.register_texts(document_id=DOC_ID, texts=texts)

    assert len(calls) == 2
    assert store._collection.count() == 0


def test_add_failure_in_a_later_batch_removes_the_added_vectors(store, monkeypatch):
    _fake_embeddings(monkeypatch)
    real_add = store._collection.add
    n = {"add": 0}

    class _Collection:
        def __getattr__(self, name):
            return getattr(real_collection, name)

        def add(self, **kwargs):
            n["add"] += 1
            if n["add"] == 2:
                raise RuntimeError("add failed")
            return real_add(**kwargs)

    real_collection = store._collection
    store._collection = _Collection()

    with pytest.raises(RuntimeError, match="add failed"):
        store.register_texts(document_id=DOC_ID, texts=[f"text {i}" for i in range(40)])

    assert real_collection.count() == 0


def test_leftover_vectors_with_the_same_ids_are_replaced(store, monkeypatch):
    _fake_embeddings(monkeypatch)
    # 前に途中で落ちたときに残ったベクトル
    store._collection.add(ids=[f"{DOC_ID}::chunk-0"], documents=["old text"], metadatas=[{"x": 1}], embeddings=[[9.0, 9.0]])

    store.register_texts(document_id=DOC_ID, texts=["new"])

    got = store._collection.get(ids=[f"{DOC_ID}::chunk-0"], include=["documents", "embeddings"])
    assert got["documents"] == ["new"]
    assert list(got["embeddings"][0]) == [3.0, 1.0]


class _VectorStore:
    """埋め込みの成否を選べるベクトルストア。呼ばれた順を events に記録する。"""

    def __init__(self, events, fail_embedding=False):
        self.events = events
        self.fail_embedding = fail_embedding

    def embed_chunks(self, texts):
        self.events.append("embed")
        if self.fail_embedding:
            raise RuntimeError("embedding failed")
        return [[0.0, 1.0] for _ in texts]

    def register_texts(self, *, document_id, texts, base_metadata, per_chunk_metadata, embeddings=None):
        assert embeddings is not None
        self.events.append("register")
        return [f"{document_id}::chunk-{i}" for i in range(len(texts))]

    def delete(self, ids):
        self.events.append("delete")


def _indexed_doc(tmp_path):
    doc = tmp_path / "doc.md"
    doc.write_text("# Title\n\nsome text about ports\n", encoding="utf-8")
    mstore = MetadataStore(db_path=tmp_path / "sqlite.db")
    indexer.index_document(doc, vector_store=_VectorStore([]), metadata_store=mstore, replace_existing=lambda: None)
    return doc, mstore


def test_replace_existing_runs_after_the_embeddings_and_before_any_write(tmp_path):
    doc, mstore = _indexed_doc(tmp_path)
    events = []

    def delete_old():
        events.append("replace")
        ids = [c.chunk_id for c in mstore.meta_search(file_path=str(doc.resolve()), limit=100)]
        mstore.delete_by_chunk_ids(ids)

    result = indexer.index_document(doc, vector_store=_VectorStore(events), metadata_store=mstore, replace_existing=delete_old)

    assert events == ["embed", "replace", "register"]
    assert len(mstore.meta_search(file_path=str(doc.resolve()), limit=100)) == result["num_chunks"]


def test_failed_embedding_keeps_the_existing_document(tmp_path):
    doc, mstore = _indexed_doc(tmp_path)
    before = [c.chunk_id for c in mstore.meta_search(file_path=str(doc.resolve()), limit=100)]
    events = []

    with pytest.raises(RuntimeError, match="embedding failed"):
        indexer.index_document(
            doc,
            vector_store=_VectorStore(events, fail_embedding=True),
            metadata_store=mstore,
            replace_existing=lambda: events.append("replace"),
        )

    assert events == ["embed"]
    assert [c.chunk_id for c in mstore.meta_search(file_path=str(doc.resolve()), limit=100)] == before
