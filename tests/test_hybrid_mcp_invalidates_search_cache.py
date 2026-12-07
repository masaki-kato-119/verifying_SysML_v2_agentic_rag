"""索引を変える MCP のツールが、検索のキャッシュを捨てることのテスト（HybridRAG の H1）。

``mcp_server`` は import するとリポジトリの ``HybridRAG/data`` を開くので、パッケージを一時フォルダに
写し、そこで別のプロセスとして動かす（データは写した先の ``data/`` にできる）。
空のファイルはチャンクが無く埋め込みを呼ばないので、OpenAI を使わずに索引のツールを通せる。
"""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

SCRIPT = r"""
import json, sys
from pathlib import Path
import mcp_server as m

doc = Path(sys.argv[1])
cache = m.searcher.search_cache
out = {}

def seed():
    cache.set("q", [{"chunk_id": "old"}], top_k_vector=1)
    assert cache.get("q", top_k_vector=1) == [{"chunk_id": "old"}]

def run(name, fn, *args):
    seed()
    try:
        fn(*args)
        ok = True
    except Exception as e:
        ok = type(e).__name__
    out[name] = {"ok": ok, "cached": cache.get("q", top_k_vector=1)}

run("index_path", m.index_path, str(doc))
run("update_document", m.update_document, str(doc))
run("delete_document_missing", m.delete_document, str(doc) + ".missing")
run("delete_document", m.delete_document, str(doc))
# 検証で弾かれた呼び出しは索引に触れないので、キャッシュは残る
run("index_path_rejected", m.index_path, str(doc) + ".missing")
print("RESULT " + json.dumps(out, ensure_ascii=False))
"""


def test_index_tools_invalidate_search_cache(tmp_path):
    pkg = tmp_path / "HybridRAG"
    shutil.copytree(
        REPO_ROOT / "HybridRAG",
        pkg,
        ignore=shutil.ignore_patterns("data", "__pycache__"),
    )
    doc = tmp_path / "docs" / "empty.md"
    doc.parent.mkdir()
    doc.write_text("", encoding="utf-8")

    env = dict(os.environ)
    env["RAG_PRELOAD_RERANKER"] = "0"
    env["PYTHONPATH"] = str(pkg)
    env["PYTHONIOENCODING"] = "utf-8"
    env.pop("RAG_ALLOWED_BASE_DIR", None)
    proc = subprocess.run(
        [sys.executable, "-c", SCRIPT, str(doc)],
        cwd=str(pkg),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=300,
    )
    lines = [ln for ln in proc.stdout.splitlines() if ln.startswith("RESULT ")]
    assert proc.returncode == 0 and lines, proc.stderr[-3000:]
    out = json.loads(lines[-1][len("RESULT "):])

    assert out["index_path"] == {"ok": True, "cached": None}
    assert out["update_document"] == {"ok": True, "cached": None}
    # 失敗しても、索引に触れたかもしれない操作の後は捨てる
    assert out["delete_document_missing"] == {"ok": "ValueError", "cached": None}
    assert out["delete_document"]["cached"] is None
    assert out["index_path_rejected"] == {"ok": "FileNotFoundError", "cached": [{"chunk_id": "old"}]}
