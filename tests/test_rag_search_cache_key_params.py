"""検索のキャッシュのキーと、索引を変えたときの破棄のテスト（HybridRAG の H1）。

以前のキャッシュのキーは 14 個の引数だけで作られていたため、それ以外の引数
（``max_chunks_per_file``・``dynamic_weight`` など）だけが違う検索に、前の結果が返っていた。
また有効期限が無く、索引を変えても捨てなかったため、古い索引の結果を返し続けた。
"""

from pathlib import Path
from typing import List

from rag.cache import SearchCache
from rag.metadata_store import MetadataStore
from rag.search import RAGSearcher
from rag.vector_store import VectorRecord


def _record(i: int, file_path: str = "/docs/a.md") -> dict:
    return {
        "chunk_id": f"{file_path}::chunk-{i}",
        "file_name": Path(file_path).name,
        "file_path": file_path,
        "file_type": "md",
        "chunk_text": f"system engineering chunk {i}",
        "chunk_index": i,
        "page_number": None,
    }


class _FakeVectorStore:
    """登録した順に、距離の小さい順で返すベクトルストア（OpenAI を呼ばない）。"""

    def __init__(self, records: List[dict]):
        self.records = records

    def search(self, *, query_text: str, top_k: int = 10, where=None) -> List[VectorRecord]:
        out = []
        for i, r in enumerate(self.records[:top_k]):
            out.append(
                VectorRecord(
                    id=r["chunk_id"],
                    text=r["chunk_text"],
                    metadata={
                        "file_name": r["file_name"],
                        "file_path": r["file_path"],
                        "file_type": r["file_type"],
                        "chunk_index": r["chunk_index"],
                    },
                    distance=0.1 * (i + 1),
                )
            )
        return out


def _searcher(tmp_path: Path, records: List[dict]) -> RAGSearcher:
    ms = MetadataStore(db_path=tmp_path / "sqlite.db")
    ms.bulk_insert_chunks(records)
    return RAGSearcher(
        vector_store=_FakeVectorStore(records),
        metadata_store=ms,
        search_cache=SearchCache(max_size=100, persist_path=tmp_path / "search_cache.db"),
    )


def test_cache_key_includes_every_given_param():
    c = SearchCache(persist_path=None)
    base = c._generate_cache_key("q", top_k_vector=3, dynamic_weight=False)
    assert c._generate_cache_key("q", top_k_vector=3, dynamic_weight=True) != base
    assert c._generate_cache_key("q", top_k_vector=3, dynamic_weight=False) == base
    # 引数を渡す順によらない
    assert c._generate_cache_key("q", dynamic_weight=False, top_k_vector=3) == base


def test_search_with_only_max_chunks_per_file_changed_is_not_served_from_cache(tmp_path):
    s = _searcher(tmp_path, [_record(i) for i in range(4)])

    all_chunks = s.search_hybrid("system", top_k_vector=4, limit_meta=4)
    assert len(all_chunks) == 4

    # 以前は max_chunks_per_file がキーに入らず、上の 4 件がそのまま返っていた
    one_per_file = s.search_hybrid("system", top_k_vector=4, limit_meta=4, max_chunks_per_file=1)
    assert len(one_per_file) == 1
    assert s.last_timing_info.get("cache_hit") is not True

    # 同じ引数の 2 回目は当たる
    again = s.search_hybrid("system", top_k_vector=4, limit_meta=4, max_chunks_per_file=1)
    assert [r.chunk_id for r in again] == [r.chunk_id for r in one_per_file]
    assert s.last_timing_info.get("cache_hit") is True


def test_every_result_affecting_param_changes_the_key(tmp_path):
    """search_hybrid が結果に効く引数をすべてキャッシュに渡していること。"""
    s = _searcher(tmp_path, [_record(i) for i in range(2)])
    seen = []
    original = s.search_cache._generate_cache_key

    def spy(query, **kwargs):
        seen.append(kwargs)
        return original(query, **kwargs)

    s.search_cache._generate_cache_key = spy
    s.search_hybrid("system", top_k_vector=2, limit_meta=2)

    expected = {
        "top_k_vector", "limit_meta", "weight_vector", "weight_meta", "scoring",
        "dynamic_weight", "max_chunks_per_file", "context_window", "use_query_expansion",
        "use_rerank", "rerank_top_k", "use_mmr", "mmr_lambda", "mmr_top_k",
        "use_graph", "graph_depth", "graph_seed_k", "graph_max_neighbors", "graph_neighbor_weight",
        "use_local_graph_summary", "use_evidence_extraction", "evidence_max_depth",
        "file_name", "file_path", "file_type", "page_number",
    }
    # get と set の 2 回、同じ引数でキーを作る
    assert len(seen) == 2
    assert set(seen[0]) == expected
    assert seen[0] == seen[1]


def test_invalidate_drops_results_but_keeps_stats(tmp_path):
    db = tmp_path / "search_cache.db"
    c = SearchCache(max_size=10, persist_path=db)
    c.set("q", [{"chunk_id": "x"}], top_k_vector=1)
    assert c.get("q", top_k_vector=1) == [{"chunk_id": "x"}]
    c.invalidate()
    assert c.get("q", top_k_vector=1) is None
    stats = c.get_stats()
    assert stats["hits"] == 1 and stats["misses"] == 1
    # 永続化の側も空になる（作り直しても当たらない）
    c.close()
    assert SearchCache(max_size=10, persist_path=db).get("q", top_k_vector=1) is None
