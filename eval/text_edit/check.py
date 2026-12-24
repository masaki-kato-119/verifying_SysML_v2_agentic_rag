"""text_edit（F5: コメントと書式を保った編集）を、実際のモデルのファイルで確かめる。

    python eval/text_edit/check.py same  <一覧>             変更が無ければ元と同じか（書式を変えて書き直しても）
    python eval/text_edit/check.py edits <一覧> [--n 500]   要素の編集を 1 つずつ当て、変わった所だけが変わるか
    python eval/text_edit/check.py pilot <一覧> --out DIR   編集の前と後を DIR に書く。Pilot で検証したあと、
    python eval/text_edit/check.py compare --out DIR        エラーが増えていないかを比べる

<一覧> は .sysml のパスを 1 行に 1 つ書いたファイル。Pilot の検証は、sysml-mcp-server の venv で
`python eval/generation/pilot_validate.py @DIR/folders.txt`。選ぶ編集は決まっている（パスごとの乱数の種）。
"""
from __future__ import annotations

import argparse
import difflib
import functools
import json
import multiprocessing as mp
import random
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from sysml_v2_checker_advanced import mcp_server  # noqa: E402
from sysml_v2_checker_advanced import text_edit as te  # noqa: E402

# 1 つのファイルに何通りも編集を試すので、元のテキストの解析を使い回す（時間のほとんどは構文解析）
te.parse_sysml_with_semantic_model = functools.lru_cache(maxsize=2)(te.parse_sysml_with_semantic_model)

NEW = "attribute addedByCheck;"
RENAMED = "renamedByCheck"


def read(path: str) -> str:
    return Path(path).read_bytes().decode("utf-8", errors="replace").lstrip("\ufeff")


def squash(text: str) -> str:
    """コメントを落とし、空白と字下げを変えて書き直したもの（LLM の書き直しの代わり）。"""
    out, depth, line = [], 0, ""
    for t in te.tokenize(text):
        if t.text == "}":
            if line:
                out.append("  " * depth + line)
                line = ""
            depth = max(depth - 1, 0)
        line += (" " if line else "") + t.text
        if t.text in ("{", "}", ";") or t.kind == te.SysMLMinLexer.DOC_COMMENT:
            out.append("  " * depth + line)
            line = ""
        depth += t.text == "{"
    return "\n".join(out + ([line] if line else [])) + "\n"


def texts(text: str) -> list[str]:
    return [te._unquote(te._plain(t)) for t in te.tokenize(text)]


def changed_lines(old: str, new: str) -> tuple[list[str], list[str]]:
    lines = list(difflib.unified_diff(old.split("\n"), new.split("\n"), n=0, lineterm=""))[2:]
    return [x[1:] for x in lines if x[0] == "-"], [x[1:] for x in lines if x[0] == "+"]


def errors(text: str) -> int:
    return sum(1 for i in mcp_server.lint_sysml_text(text)["issues"] if i["severity"] == "error")


# ---------------------------------------------------------------- 変更なし

def check_same(path: str) -> list[tuple[str, str, str]]:
    text = read(path)
    out = []
    try:
        if te.merge_text(text, text) != text:
            out.append(("same: 変わった", path, ""))
        rewritten = squash(text)
        if texts(rewritten) == texts(text) and te.merge_text(text, rewritten) != text:
            out.append(("rewritten: 変わった", path, ""))
    except Exception as e:  # noqa: BLE001 -- 数えて報告する
        out.append((f"例外 {type(e).__name__}", path, str(e)[:300]))
    return out or [("ok", path, "")]


# ---------------------------------------------------------------- 編集

def elements(m: te.ModelText) -> list[str]:
    return [i for i, e in m.nodes.items() if e["name"] and e["source_range"] and e["type"].endswith(("_def", "_usage"))]


def edits_for(path: str, text: str) -> list[tuple[str, dict]]:
    """1 つのファイルに試す編集。"""
    m = te.ModelText("", text)
    if m.broken is not None:
        return []
    rng = random.Random(Path(path).as_posix().split("/", 1)[-1])
    ids = elements(m)
    parents = [i for i, e in m.nodes.items() if e["type"] in ("package", "part_def", "part_usage") and e["source_range"]]
    out = []
    if parents:
        out.append(("insert", {"op": "insert", "parent": rng.choice(parents), "text": NEW}))
    if ids:
        out.append(("delete", {"op": "delete", "target": rng.choice(ids)}))
        out.append(("rename", {"op": "rename", "target": rng.choice(ids), "name": RENAMED}))
        target = rng.choice(ids)
        try:
            member = m.member(target)
            own = text[m.tokens[member.first].start:m.tokens[member.last].end]
            out.append(("replace", {"op": "replace", "target": target, "text": squash(own)}))
        except te.EditError:
            pass
        target = rng.choice(ids)
        parent = m.nodes[target]["parent_id"]
        if parent in parents:
            out.append(("move", {"op": "move", "target": target, "parent": parent}))
    return out


def problem(kind: str, change: dict, text: str, r: te.EditResult) -> str:
    """編集の結果がおかしければ、その理由。"""
    new = r.files["f"]
    removed, added = changed_lines(text, new)
    if kind == "replace":
        return "" if new == text else "書式だけ違うのに変わった"
    if kind == "insert":
        tokens = Counter(texts(new)) - Counter(texts(text)) - Counter(texts(NEW))
        if set(tokens) - {"{", "}"}:
            return "ほかのトークンが変わった"
        return "" if len(removed) <= 1 else "行が消えた"
    if kind == "delete":
        return "" if not Counter(texts(new)) - Counter(texts(text)) and len(added) <= 1 else "行が足された"
    if kind == "move":
        return "" if Counter(texts(new)) == Counter(texts(text)) else "トークンが変わった"
    back = [t if t != RENAMED else None for t in texts(new)]
    old = te._unquote(change["target"].rsplit("::", 1)[-1].split("#")[0])
    if any(a is not None and a != b or a is None and b != old for a, b in zip(back, texts(text))):
        return "名前のほかも変わった"
    return "lint のエラーが増えた" if errors(new) > errors(text) else ""


def check_edits(path: str) -> list[tuple[str, str, str]]:
    text = read(path)
    out = []
    for kind, change in edits_for(path, text):
        shown = json.dumps(change, ensure_ascii=False)[:200]
        try:
            r = te.apply_changes({"f": text}, [change])
        except te.EditError as e:
            out.append((f"{kind}: 断った", path, f"{shown} {e}"[:400]))
            continue
        except Exception as e:  # noqa: BLE001 -- 数えて報告する
            out.append((f"{kind}: 例外 {type(e).__name__}", path, f"{shown} {e}"[:400]))
            continue
        why = problem(kind, change, text, r)
        detail = "\n".join(x[:160] for part in changed_lines(text, r.files["f"]) for x in part[:6])
        out.append((f"{kind}: {'NG ' + why if why else 'ok'}", path, f"{shown}\n{detail}"))
        if r.unverified:
            out.append(("rename: 確かめられない参照あり", path, f"{shown} {r.unverified[:2]}"))
    return out


def run(check, files: list[str], jobs: int, show: int) -> int:
    counts, shown = Counter(), Counter()
    with mp.Pool(jobs) as pool:
        for rows in pool.imap_unordered(check, files, chunksize=4):
            for kind, path, detail in rows:
                counts[kind] += 1
                if not kind.endswith("ok") and shown[kind] < show:
                    shown[kind] += 1
                    print(f"## {kind}\n{path}\n{detail}", flush=True)
    for kind, n in sorted(counts.items()):
        print(f"{n:6} {kind}")
    return int(any("NG" in k or "例外" in k or "変わった" in k for k in counts))


# ---------------------------------------------------------------- Pilot

def write_pair(job: tuple[int, str, str]) -> list[str]:
    n, path, out = job
    text = read(path)
    folders = []
    for kind, change in edits_for(path, text):
        if kind == "delete":
            continue  # 消した要素への参照が残るのは、編集の誤りではない
        try:
            new = te.apply_changes({"f": text}, [change]).files["f"]
        except te.EditError:
            continue
        if new == text:
            continue
        for name, body in (("before", text), (kind, new)):
            folder = Path(out) / f"{n:04}" / name
            folder.mkdir(parents=True, exist_ok=True)
            (folder / "M.sysml").write_text(body, encoding="utf-8", newline="")
            folders.append(str(folder))
        (Path(out) / f"{n:04}" / f"{kind}.json").write_text(
            json.dumps({"source": path, "change": change}, ensure_ascii=False), encoding="utf-8")
    return folders


def compare(out: Path) -> int:
    counts, worse = Counter(), []
    for change in sorted(out.glob("*/*.json")):
        before, after = (json.loads((change.parent / d / "pilot.json").read_text(encoding="utf-8"))
                         for d in ("before", change.stem))
        if "failed" in before or "failed" in after:
            counts[f"{change.stem}: Pilot が答えなかった"] += 1
            continue
        more = after["errors"] > before["errors"]
        counts[f"{change.stem}: {'エラーが増えた' if more else 'ok'}"] += 1
        if more:
            old = Counter(i["message"] for f in before["files"].values() for i in f["issues"] if i["severity"] == "error")
            new = Counter(i["message"] for f in after["files"].values() for i in f["issues"] if i["severity"] == "error")
            worse.append((change, before["errors"], after["errors"], list((new - old))[:2]))
    for change, a, b, messages in worse:
        info = json.loads(change.read_text(encoding="utf-8"))
        print(f"## {change.parent.name}/{change.stem} {a} -> {b}\n{info['source']}\n{info['change']}\n{messages}")
    for kind, n in sorted(counts.items()):
        print(f"{n:6} {kind}")
    return int(bool(worse))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["same", "edits", "pilot", "compare"])
    ap.add_argument("list", nargs="?")
    ap.add_argument("--n", type=int, default=0, help="調べるファイルの数（0 なら全部）")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--show", type=int, default=5)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if a.mode == "compare":
        return compare(a.out)
    lines = Path(a.list).read_text(encoding="utf-8").splitlines()
    files = [line.strip() for line in lines if line.strip() and not line.startswith("#")]
    random.Random(a.seed).shuffle(files)
    files = files[:a.n] if a.n else files
    if a.mode != "pilot":
        return run(check_same if a.mode == "same" else check_edits, files, a.jobs, a.show)
    with mp.Pool(a.jobs) as pool:
        found = pool.map(write_pair, [(n, f, str(a.out)) for n, f in enumerate(files)], chunksize=4)
    folders = list(dict.fromkeys(f for part in found for f in part))
    (a.out / "folders.txt").write_text("\n".join(folders) + "\n", encoding="utf-8")
    print(f"{len(folders)} folders")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
