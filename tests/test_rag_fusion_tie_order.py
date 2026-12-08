"""融合の同点の並びが、文字列のハッシュの種によらず決まることのテスト（HybridRAG の M2）。

以前の 3 つの融合（rank・score・rrf）は ``set(vec_ids) | set(meta_ids)`` を回して結果を作り、点数で
安定ソートしていたので、同点の並びが ``PYTHONHASHSEED`` で決まり、起動ごとに変わった。
今は「ベクトル検索の順位、次に全文検索の順位」の順に候補を作るので、同点もその順に並ぶ。
"""

import json
import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

# ベクトル側と全文側に、同じ順位の別々のチャンクを 8 件ずつ置く（重みが等しいので順位ごとに同点になる）
SCRIPT = r"""
import json
from rag.metadata_store import ChunkMetadata
from rag.search_scoring import combine_for_hybrid, combine_for_hybrid_rrf, combine_for_hybrid_with_scores
from rag.vector_store import VectorRecord

def meta(cid, bm25):
    return ChunkMetadata(id=1, chunk_id=cid, file_name="f.md", file_path="/f.md", file_type="md",
                         chunk_text="t", chunk_index=0, page_number=None,
                         created_at="2020-01-01T00:00:00", updated_at="2020-01-01T00:00:00", bm25_score=bm25)

vec = [VectorRecord(id=f"/docs/vector-{i}.md::chunk-{i}", text="t", metadata={}, distance=0.1 * (i + 1)) for i in range(8)]
met = [meta(f"/docs/fulltext-{i}.md::chunk-{i}", -1.0 * (8 - i)) for i in range(8)]
# 全部同点になる入力（score モードで距離も bm25 も同じ）
vec_flat = [VectorRecord(id=f"/docs/flat-v{i}.md::chunk-0", text="t", metadata={}, distance=0.5) for i in range(6)]
met_flat = [meta(f"/docs/flat-m{i}.md::chunk-0", -2.0) for i in range(6)]

out = {
    "rank": [r.chunk_id for r in combine_for_hybrid(vec, met, weight_vector=0.5, weight_meta=0.5)],
    "rrf": [r.chunk_id for r in combine_for_hybrid_rrf(vec, met, weight_vector=0.5, weight_meta=0.5)],
    "score": [r.chunk_id for r in combine_for_hybrid_with_scores(vec, met, weight_vector=0.5, weight_meta=0.5)],
    "score_flat": [r.chunk_id for r in combine_for_hybrid_with_scores(vec_flat, met_flat, weight_vector=0.5, weight_meta=0.5)],
}
print(json.dumps(out))
"""


def _run(seed: str) -> dict:
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = seed
    env["PYTHONPATH"] = str(REPO_ROOT / "HybridRAG")
    proc = subprocess.run(
        [sys.executable, "-c", SCRIPT], env=env, capture_output=True, text=True, encoding="utf-8", timeout=120
    )
    assert proc.returncode == 0, proc.stderr[-2000:]
    return json.loads(proc.stdout.strip().splitlines()[-1])


def test_fusion_order_does_not_depend_on_the_hash_seed():
    runs = [_run(seed) for seed in ("0", "1", "2", "3")]
    assert all(r == runs[0] for r in runs[1:])


def test_ties_follow_vector_then_fulltext_order():
    out = _run("1")
    interleaved = []
    for i in range(8):
        interleaved += [f"/docs/vector-{i}.md::chunk-{i}", f"/docs/fulltext-{i}.md::chunk-{i}"]
    assert out["rank"] == interleaved
    assert out["rrf"] == interleaved
    assert out["score_flat"] == [f"/docs/flat-v{i}.md::chunk-0" for i in range(6)] + [
        f"/docs/flat-m{i}.md::chunk-0" for i in range(6)
    ]
