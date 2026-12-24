"""生成の評価（F2）: 課題ごとに LLM にモデルを書かせ、Pilot・チェッカー・仕様の網羅・意味の誤りを表にする。

    .venv\\Scripts\\python.exe -I eval\\generation\\run.py prompt <課題>              # 書かせる文面（Claude 用）
    .venv\\Scripts\\python.exe -I eval\\generation\\run.py generate --run <名前> --model gpt-6-luna [--split dev]
    .venv\\Scripts\\python.exe -I eval\\generation\\run.py split --run <名前>         # raw_response.txt をファイルに分ける
    .venv\\Scripts\\python.exe -I eval\\generation\\run.py measure --run <名前>       # Pilot（別の venv）とチェッカーで測る
    .venv\\Scripts\\python.exe -I eval\\generation\\run.py compare --run <名前> --b measure_rust.json  # 2 つの結果を比べる
    .venv\\Scripts\\python.exe -I eval\\generation\\run.py table --run <名前> [<名前>...]

置き場所: runs/<名前>/<課題>/（raw_response.txt、*.sysml、meta.json、pilot.json、measure.json）、
runs/<名前>/SUMMARY.md。今の状態の基準（ループなし、1 回で書き切る。検証ツール・チェックリスト・見本なし）を測る。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1]))

import measure  # noqa: E402

RUNS = HERE / "runs"
PILOT_PYTHON = os.environ.get("PILOT_PYTHON", r"C:\test\SysMLv2_pilot\sysml-mcp-server\.venv\Scripts\python.exe")

PROMPT = """次の課題の SysML v2 モデルを、SysML v2 のテキスト記法（.sysml）で書いてください。

- ファイルは課題の指示どおりに分け、すべて同じフォルダに置く前提で書いてください（ほかのファイルの要素は import して使う）。
- 標準ライブラリ（ScalarValues、ISQ、SI など）は必要に応じて import してください。
- 出力は各ファイルを次の形で並べ、ほかの説明は書かないでください。

=== file: <ファイル名>.sysml ===
<ファイルの中身>

課題:

{spec}
"""


def prompt_for(task: measure.Task) -> str:
    return PROMPT.format(spec=task.spec)


def split_files(response: str) -> dict[str, str]:
    files: dict[str, str] = {}
    # 見出しが前の行の末尾に続くことがある（`}=== file: B.sysml ===`）。行頭に出す
    response = re.sub(r"(?<!\n)(=== file: *[^\n]+?\.sysml *===)", r"\n\1", response)
    parts = re.split(r"^=== file: *(.+?\.sysml) *===\s*$", response, flags=re.M)
    for name, body in zip(parts[1::2], parts[2::2]):
        body = re.sub(r"^```[a-z]*\s*\n|\n```\s*$", "", body.strip())  # 念のためコードフェンスを外す
        files[Path(name.strip()).name] = body.strip() + "\n"
    return files


def write_split(folder: Path) -> int:
    for old in folder.glob("*.sysml"):
        old.unlink()
    files = split_files((folder / "raw_response.txt").read_text(encoding="utf-8"))
    for name, body in files.items():
        (folder / name).write_text(body, encoding="utf-8")
    return len(files)


# ---------------------------------------------------------------- generate (OpenAI)

class Budget:
    """トークンと費用の上限。超えたら、まだ始めていない課題を始めない。"""

    def __init__(self, max_tokens: int, price_in: float | None, price_out: float | None, max_usd: float | None):
        self.max_tokens, self.price_in, self.price_out, self.max_usd = max_tokens, price_in, price_out, max_usd
        self.tokens = 0
        self.usd = 0.0

    def add(self, tin: int, tout: int) -> None:
        self.tokens += tin + tout
        if self.price_in is not None and self.price_out is not None:
            self.usd += tin / 1e6 * self.price_in + tout / 1e6 * self.price_out

    def exhausted(self) -> bool:
        return self.tokens >= self.max_tokens or (self.max_usd is not None and self.usd >= self.max_usd)


def generate_one(model: str, task: measure.Task, folder: Path, budget: Budget, force: bool) -> str:
    import openai

    if (folder / "raw_response.txt").exists() and not force:
        return f"skip {task.id}"
    if budget.exhausted():
        return f"budget {task.id}: not started"
    start = time.time()
    response = openai.OpenAI().responses.create(model=model, input=prompt_for(task))
    seconds = time.time() - start
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "raw_response.txt").write_text(response.output_text, encoding="utf-8")
    usage = response.usage
    tin, tout = usage.input_tokens, usage.output_tokens
    budget.add(tin, tout)
    n = write_split(folder)
    meta = {"writer": "openai", "model": model, "response_model": getattr(response, "model", None),
            "seconds": round(seconds, 1), "input_tokens": tin, "output_tokens": tout,
            "reasoning_tokens": getattr(getattr(usage, "output_tokens_details", None), "reasoning_tokens", None),
            "files": n}
    (folder / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    return f"{task.id}: {n} files, {tin}+{tout} tokens, {seconds:.0f} s (total {budget.tokens} tokens" + (
        f", ${budget.usd:.2f})" if budget.price_in is not None else ")")


def cmd_generate(args) -> None:
    tasks = measure.load_tasks(args.split, args.tasks)
    budget = Budget(args.max_tokens, args.price_in, args.price_out, args.max_usd)
    run = RUNS / args.run
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        for line in pool.map(lambda t: generate_one(args.model, t, run / t.id, budget, args.force), tasks):
            print(line, flush=True)
    print(f"tokens {budget.tokens}" + (f", ${budget.usd:.2f}" if args.price_in is not None else ""))


# ---------------------------------------------------------------- measure

def measure_folder(task: measure.Task, folder: Path, lint=measure.lint_in_process) -> dict:
    asts = measure.parse_folder(folder)
    found = measure.all_nodes(asts)
    return {"task": task.id, "files": len(asts), "checker": measure.checker(folder, lint),
            "coverage": measure.coverage(task, found), "semantic": measure.semantic_errors(asts)}


def run_folders(run: Path, tasks: list[measure.Task]) -> list[tuple[measure.Task, Path]]:
    # 1 回で書き切る run は raw_response.txt、書く → 検証 → 直すの run（loop_client.py）は .sysml を直接書く
    return [(t, run / t.id) for t in tasks
            if (run / t.id / "raw_response.txt").exists() or any((run / t.id).glob("*.sysml"))]


def rounds(folder: Path) -> tuple[int | None, str | None]:
    """往復の数と、最後の状態（review_sysml_model の記録。1 回で書き切る run には無い）。"""
    path = folder / ".sysml_review.json"
    if not path.exists():
        return None, None
    last = json.loads(path.read_text(encoding="utf-8"))["rounds"][-1]
    return last["round"], last["status"]


def cmd_measure(args) -> None:
    run = RUNS / args.run
    pairs = run_folders(run, measure.load_tasks("all", args.tasks))
    todo = [str(f) for _, f in pairs if args.force or not (f / "pilot.json").exists()]
    if todo and not args.no_pilot:
        subprocess.run([PILOT_PYTHON, "-I", str(HERE / "pilot_validate.py"), *todo], check=True)
    lint = measure.lint_in_process
    if args.checker_mcp:
        cache = measure.lint_over_stdio(args.checker_mcp, [f for _, f in pairs])
        lint = lambda path, folder: cache[str(path)]  # noqa: E731
    for task, folder in pairs:
        result = measure_folder(task, folder, lint)
        (folder / args.out).write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{task.id}: coverage {result['coverage']['ok']}/{result['coverage']['total']}, "
              f"checker errors {result['checker']['errors']}, semantic {result['semantic']['total']}", flush=True)


# ---------------------------------------------------------------- table

SEMANTIC = ("verify_literal", "exhibit_unbound", "boundary_bypass", "inherited_name")


def row(task: measure.Task, folder: Path) -> dict | None:
    if not (folder / "measure.json").exists():
        return None
    m = json.loads((folder / "measure.json").read_text(encoding="utf-8"))
    p = json.loads((folder / "pilot.json").read_text(encoding="utf-8")) if (folder / "pilot.json").exists() else {}
    meta = json.loads((folder / "meta.json").read_text(encoding="utf-8")) if (folder / "meta.json").exists() else {}
    return {"task": task.id, "size": task.size, "split": task.split, "files": m["files"],
            "pilot_errors": p.get("errors"), "pilot_syntax": p.get("syntax_errors"), "pilot_failed": p.get("failed"),
            "checker_errors": m["checker"]["errors"], "checker_warnings": m["checker"]["warnings"],
            "coverage": m["coverage"]["rate"], **{k: m["semantic"][k]["count"] for k in SEMANTIC},
            "tokens": (meta.get("input_tokens") or 0) + (meta.get("output_tokens") or 0) or meta.get("subagent_tokens"),
            "seconds": meta.get("seconds"), "rounds": rounds(folder)[0], "status": rounds(folder)[1]}


def _fmt(v, pct=False) -> str:
    if v is None:
        return "—"
    if pct:
        return f"{v * 100:.0f}%"
    return str(v)


def summarize(rows: list[dict]) -> dict:
    n = len(rows)
    pilot = [r for r in rows if r["pilot_errors"] is not None]
    return {
        "tasks": n,
        "pilot_clean": f"{sum(1 for r in pilot if r['pilot_errors'] == 0)} / {len(pilot)}",
        "pilot_syntax_clean": f"{sum(1 for r in pilot if r['pilot_syntax'] == 0)} / {len(pilot)}",
        "pilot_errors": sum(r["pilot_errors"] for r in pilot),
        "coverage": sum(r["coverage"] for r in rows) / n if n else None,
        **{k: sum(r[k] for r in rows) for k in SEMANTIC},
        "tokens": sum(r["tokens"] or 0 for r in rows),
    }


def table(run_name: str) -> str:
    run = RUNS / run_name
    rows = [r for t, f in run_folders(run, measure.load_tasks()) if (r := row(t, f))]
    meta = next((json.loads(p.read_text(encoding="utf-8")) for p in sorted(run.glob("*/meta.json"))), {})
    lines = [f"# 生成の評価: {run_name}", "",
             f"- 書き手: {meta.get('writer', '?')} {meta.get('model', '')}",
             "- Pilot: フォルダごとに検証（validate_sysml に directory を渡したときと同じ）。エラーは構文エラーを含む数",
             "- 網羅: 課題の「網羅のチェック」の項目のうち、モデルにあるものの割合",
             "- 意味の誤り: verify_literal（検証の判定がリテラル）、exhibit_unbound（状態機械の入力が未接続）、"
             "boundary_bypass（境界ポートを経ない接続）、inherited_name（継承名の再宣言）", "",
             "## まとめ", "",
             "| 区分 | 課題 | Pilot エラー 0 | 構文エラー 0 | Pilot エラー計 | 網羅 | 検証リテラル | 入力未接続 | 境界の迂回 | 継承名 | トークン |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for label, part in (("dev", [r for r in rows if r["split"] == "dev"]),
                        ("held-out", [r for r in rows if r["split"] == "heldout"]), ("全体", rows)):
        if not part:
            continue
        s = summarize(part)
        lines.append(f"| {label} | {s['tasks']} | {s['pilot_clean']} | {s['pilot_syntax_clean']} | {s['pilot_errors']} | "
                     f"{_fmt(s['coverage'], True)} | " + " | ".join(str(s[k]) for k in SEMANTIC) + f" | {s['tokens']} |")
    lines += ["", "## 課題ごと", "",
              "| 課題 | 規模 | 区分 | ファイル | Pilot エラー（構文） | チェッカー エラー / 警告 | 網羅 | 検証リテラル | 入力未接続 | 境界の迂回 | 継承名 | 往復 | トークン | 秒 |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        pilot = "失敗" if r["pilot_failed"] else f"{_fmt(r['pilot_errors'])}（{_fmt(r['pilot_syntax'])}）"
        lines.append(f"| {r['task']} | {r['size']} | {r['split']} | {r['files']} | {pilot} | "
                     f"{r['checker_errors']} / {r['checker_warnings']} | {_fmt(r['coverage'], True)} | "
                     + " | ".join(str(r[k]) for k in SEMANTIC)
                     + f" | {_fmt(r['rounds'])}{'（' + r['status'] + '）' if r['status'] else ''} | {_fmt(r['tokens'])} | {_fmt(r['seconds'])} |")
    text = "\n".join(lines) + "\n"
    (run / "SUMMARY.md").write_text(text, encoding="utf-8")
    return text


def cmd_compare(args) -> int:
    """同じフォルダの 2 つの結果（例: Python と Rust のチェッカー）が、課題ごとに同じかを数える。"""
    differ = 0
    for name in args.run:
        same = 0
        for folder in sorted(p for p in (RUNS / name).iterdir() if (p / args.a).exists()):
            a = json.loads((folder / args.a).read_text(encoding="utf-8"))
            b_path = folder / args.b
            b = json.loads(b_path.read_text(encoding="utf-8")) if b_path.exists() else None
            if a == b:
                same += 1
            else:
                differ += 1
                keys = [k for k in a if b is None or a.get(k) != b.get(k)]
                print(f"{name}/{folder.name}: differ in {keys}")
        print(f"{name}: {same} same")
    print(f"differ {differ}")
    return 1 if differ else 0


def cmd_versus(args) -> None:
    """2 つの run を、両方にある課題だけで比べる（例: 1 回で書き切る基準と、書く → 検証 → 直す）。"""
    tasks = measure.load_tasks()
    both = [(t, a, b) for t in tasks
            if (a := row(t, RUNS / args.run / t.id)) and (b := row(t, RUNS / args.b / t.id))]
    print("| 区分 | run | 課題 | Pilot エラー 0 | Pilot エラー計 | 網羅 | " + " | ".join(SEMANTIC) + " | 往復（平均） |")
    print("|---|---|---|---|---|---|" + "---|" * (len(SEMANTIC) + 1))
    for split in ("dev", "heldout"):
        part = [x for x in both if x[0].split == split]
        for name, rows in ((args.run, [a for _, a, _ in part]), (args.b, [b for _, _, b in part])):
            if rows:
                s = summarize(rows)
                n = [r["rounds"] for r in rows if r["rounds"]]
                mean = f"{sum(n) / len(n):.1f}" if n else "—"
                print(f"| {split} | {name} | {s['tasks']} | {s['pilot_clean']} | {s['pilot_errors']} | "
                      f"{_fmt(s['coverage'], True)} | " + " | ".join(str(s[k]) for k in SEMANTIC) + f" | {mean} |")


def cmd_table(args) -> None:
    for name in args.run:
        print(table(name))


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prompt", help="課題の文面を出す")
    p.add_argument("task")
    p = sub.add_parser("generate", help="OpenAI の API で書かせる")
    p.add_argument("--run", required=True)
    p.add_argument("--model", required=True)
    p.add_argument("--split", default="all", choices=["all", "dev", "heldout"])
    p.add_argument("--tasks", nargs="*")
    p.add_argument("--jobs", type=int, default=4)
    p.add_argument("--force", action="store_true")
    p.add_argument("--max-tokens", type=int, default=2_000_000, help="全課題の入出力トークンの上限")
    p.add_argument("--price-in", type=float, help="入力 100 万トークンの値段（ドル）")
    p.add_argument("--price-out", type=float, help="出力 100 万トークンの値段（ドル）")
    p.add_argument("--max-usd", type=float, help="費用の上限（--price-in/--price-out と使う）")
    p = sub.add_parser("split", help="raw_response.txt をファイルに分ける")
    p.add_argument("--run", required=True)
    p = sub.add_parser("measure", help="Pilot とチェッカーで測る")
    p.add_argument("--run", required=True)
    p.add_argument("--tasks", nargs="*")
    p.add_argument("--force", action="store_true", help="pilot.json があっても検証し直す")
    p.add_argument("--no-pilot", action="store_true")
    p.add_argument("--checker-mcp", help="チェッカーを stdio の MCP サーバーで動かす（コマンド。例: Rust の "
                   "sysml_v2_checker_mcp.exe）。既定は同じプロセスの Python のチェッカー")
    p.add_argument("--out", default="measure.json", help="書き出すファイルの名前（既定 measure.json）")
    p = sub.add_parser("compare", help="2 つの measure の結果（チェッカー・網羅・意味の誤り）を比べる")
    p.add_argument("--run", nargs="+", required=True)
    p.add_argument("--a", default="measure.json")
    p.add_argument("--b", required=True)
    p = sub.add_parser("versus", help="2 つの run を、両方にある課題だけで比べる")
    p.add_argument("--run", required=True)
    p.add_argument("--b", required=True)
    p = sub.add_parser("table", help="結果を表にする")
    p.add_argument("--run", nargs="+", required=True)
    args = ap.parse_args()
    if args.cmd == "prompt":
        print(prompt_for(measure.load_tasks(ids=[args.task])[0]))
    elif args.cmd == "generate":
        cmd_generate(args)
    elif args.cmd == "split":
        for folder in sorted((RUNS / args.run).iterdir()):
            if (folder / "raw_response.txt").exists():
                print(folder.name, write_split(folder))
    elif args.cmd == "measure":
        cmd_measure(args)
    elif args.cmd == "compare":
        sys.exit(cmd_compare(args))
    elif args.cmd == "versus":
        cmd_versus(args)
    else:
        cmd_table(args)


if __name__ == "__main__":
    main()
