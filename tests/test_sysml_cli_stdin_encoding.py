"""CLI の標準入力と標準エラーが UTF-8 になることのテスト（sysml_v2_checker_advanced の C-M2）。

`__main__.py` は標準出力だけを UTF-8 にしていたので、標準入力と標準エラーはロケールの文字コード
（日本語の Windows では cp932）のままだった。UTF-8 の SysML を標準入力で渡すと日本語の名前が
文字化けして構文エラーになり、エラーの文面も UTF-8 ではなかった（Rust 移植の一致確認で見つかった）。

ロケールに左右されないよう、子プロセスの文字コードを PYTHONIOENCODING で cp932 にして確かめる。
"""

import json
import os
import subprocess
import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[1]
# 名前の ID は ASCII だけなので、日本語は引用符の名前と doc に置く
_SRC = "package '車両' {\n    doc /* 車両のモデル */\n    part def 'エンジン';\n    part e : 'エンジン';\n}\n"


def _run(args, stdin: bytes = b""):
    env = dict(os.environ, PYTHONIOENCODING="cp932", PYTHONUTF8="0")
    return subprocess.run(
        [sys.executable, "-m", "sysml_v2_checker_advanced", *args],
        input=stdin,
        capture_output=True,
        cwd=_REPO,
        env=env,
        timeout=120,
    )


def test_json_from_stdin_keeps_japanese_names():
    result = _run(["--json"], _SRC.encode("utf-8"))
    assert result.returncode == 0, result.stderr.decode("utf-8", "replace")
    output = json.loads(result.stdout.decode("utf-8"))
    text = json.dumps(output["ast"], ensure_ascii=False)
    assert "車両" in text and "エンジン" in text and "車両のモデル" in text


def test_stdin_gives_same_output_as_file(tmp_path):
    path = tmp_path / "model.sysml"
    path.write_bytes(_SRC.encode("utf-8"))
    for args in (["--json"], ["--ast-only"], []):
        from_stdin = _run(args, _SRC.encode("utf-8"))
        from_file = _run([str(path), *args])
        assert (from_stdin.returncode, from_stdin.stdout) == (from_file.returncode, from_file.stdout), args


def test_stderr_is_utf8():
    missing = _run(["存在しない.sysml"])
    assert missing.returncode == 1
    assert missing.stderr.decode("utf-8").strip() == "エラー: ファイル '存在しない.sysml' が見つかりません"

    broken = _run([], "package '車両' {".encode("utf-8"))
    assert broken.returncode == 1
    message = broken.stderr.decode("utf-8")
    assert message.startswith("パースエラー: ")


def test_invalid_utf8_on_stdin_fails_like_file(tmp_path):
    data = b"package P { \xff }"
    path = tmp_path / "bad.sysml"
    path.write_bytes(data)
    from_stdin = _run(["--json"], data)
    from_file = _run([str(path), "--json"])
    # どちらも UnicodeDecodeError（直す前の標準入力は surrogateescape で読み、字句エラーになっていた）
    last = from_stdin.stderr.decode("utf-8").strip().splitlines()[-1]
    assert from_stdin.returncode == from_file.returncode == 1
    assert last == from_file.stderr.decode("utf-8").strip().splitlines()[-1]
    assert last.startswith("UnicodeDecodeError: 'utf-8' codec can't decode byte 0xff")
