"""自作の要求の追跡（requirement_trace）を、Pilot の trace_sysml と比べる（F3）。

    .venv\\Scripts\\python.exe -I eval\\generation\\trace_compare.py --run <名前かフォルダ> [...] [--force] [--jobs 8]

各フォルダで Pilot の追跡（pilot_trace.py、Pilot の venv）を取り、自作の追跡と比べる。数えるもの:

- フォルダ: 表が全部同じ（要求の行と各欄、関係の text と行番号、allocations）
- 要求の行: (ファイル, 名前, 種類) が両方にある／Pilot だけ／自作だけ
- 両方にある行の、満たされているか（satisfiedBy が空でないか）・検証されているかが同じか（状態）
- 違う欄ごとの数（qname・definition・doc・line・satisfiedBy・verifiedBy など）と、行の順（ファイルの中の順）

Pilot は構文エラーの後ろの要素を落とし、自作はエラー回復で読めた部分を読むので、構文エラーのあるフォルダは
分けて数える（Pilot の構文エラーは pilot.json。無ければ pilot_validate.py で取る）。
Pilot はファイルの並びを決まった順にしない（ハッシュの集合）ので、行の順はファイルの中だけで比べる。
"""

from __future__ import annotations

import argparse
import collections
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

PILOT_PYTHON = os.environ.get("PILOT_PYTHON", r"C:\test\SysMLv2_pilot\sysml-mcp-server\.venv\Scripts\python.exe")
FIELDS = ("qname", "shortName", "definition", "doc", "line")


def ours(folder: Path) -> dict:
    from sysml_v2_checker_advanced.requirement_trace import Trace, unit_from_text

    units = [unit_from_text(p.name, p.read_text(encoding="utf-8")) for p in sorted(folder.glob("*.sysml"))]
    return Trace(units).to_dict()


def keyed(rows: list) -> dict:
    """(ファイル, 名前, 種類, 同じ組の何番目か) -> 行。同じ名前の要求が 1 つのファイルに複数ある（入れ子）ことがある。"""
    seen: collections.Counter = collections.Counter()
    out = {}
    for r in rows:
        k = (r["path"], r["name"], r["kind"])
        out[k + (seen[k],)] = r
        seen[k] += 1
    return out


def compare_folder(folder: Path) -> dict:
    pilot = json.loads((folder / "pilot_trace.json").read_text(encoding="utf-8"))
    if "failed" in pilot:
        return {"folder": str(folder), "failed": True}
    mine = ours(folder)
    p_rows = keyed(pilot["requirements"])
    m_rows = keyed(mine["requirements"])
    both = [k for k in p_rows if k in m_rows]
    status = lambda r: (bool(r["satisfiedBy"]), bool(r["verifiedBy"]))  # noqa: E731
    fields = collections.Counter()
    examples = {}
    for k in both:
        for f in FIELDS:
            if p_rows[k].get(f) != m_rows[k].get(f):
                fields[f] += 1
                examples.setdefault(f, (k, p_rows[k].get(f), m_rows[k].get(f)))
        for f in ("satisfiedBy", "verifiedBy"):
            a = [(x["text"], x["line"]) for x in p_rows[k][f]]
            b = [(x["text"], x["line"]) for x in m_rows[k][f]]
            if a != b:
                name = f + (" (数)" if len(a) != len(b) else " (text・行)")
                fields[name] += 1
                examples.setdefault(name, (k, a[:2], b[:2]))
    for path in {k[0] for k in both}:
        if [k for k in p_rows if k in m_rows and k[0] == path] != [k for k in m_rows if k in p_rows and k[0] == path]:
            fields["行の順"] += 1
            examples.setdefault("行の順", path)
    if pilot["allocations"] != mine["allocations"]:
        fields["allocations"] += 1
        examples.setdefault("allocations", (pilot["allocations"][:1], mine["allocations"][:1]))
    syntax = 0
    if (folder / "pilot.json").exists():
        syntax = json.loads((folder / "pilot.json").read_text(encoding="utf-8")).get("syntax_errors") or 0
    return {
        "folder": str(folder),
        "same": not fields and p_rows.keys() == m_rows.keys(),
        "syntax": syntax > 0,
        "rows_both": len(both),
        "rows_pilot_only": sorted(p_rows.keys() - m_rows.keys()),
        "rows_ours_only": sorted(m_rows.keys() - p_rows.keys()),
        "status_same": sum(1 for k in both if status(p_rows[k]) == status(m_rows[k])),
        "status_differ": [(k, status(p_rows[k]), status(m_rows[k])) for k in both if status(p_rows[k]) != status(m_rows[k])],
        "fields": dict(fields),
        "examples": {k: str(v)[:500] for k, v in examples.items()},
    }


def run_pilot(script: str, folders: list[Path]) -> None:
    if not folders:
        return
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
        f.write("\n".join(str(p) for p in folders))
    try:
        subprocess.run([PILOT_PYTHON, "-I", str(HERE / script), "@" + f.name], check=True, stdout=subprocess.DEVNULL)
    finally:
        os.unlink(f.name)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run", nargs="+", required=True, help="runs/ の名前か、フォルダの並ぶディレクトリ")
    ap.add_argument("--only", help="名前にこの文字列を含むフォルダだけ")
    ap.add_argument("--force", action="store_true", help="pilot_trace.json があっても取り直す")
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--verbose", action="store_true", help="違うフォルダを全部出す（既定は構文エラーの無いものだけ）")
    ap.add_argument("--out", type=Path, help="フォルダごとの結果を JSON で書く")
    args = ap.parse_args()
    folders = []
    for name in args.run:
        base = HERE / "runs" / name if (HERE / "runs" / name).exists() else Path(name)
        folders += sorted(p for p in base.iterdir() if p.is_dir() and any(p.glob("*.sysml")))
    if args.only:
        folders = [f for f in folders if args.only in f.name]
    run_pilot("pilot_validate.py", [f for f in folders if not (f / "pilot.json").exists()])
    run_pilot("pilot_trace.py", [f for f in folders if args.force or not (f / "pilot_trace.json").exists()])
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(compare_folder, folders))
    totals: dict = {}
    field_totals: dict = {}
    for r in results:
        if r.get("failed"):
            print(f"{Path(r['folder']).name}: Pilot failed")
            continue
        group = "構文エラーあり" if r["syntax"] else "構文エラーなし"
        t = totals.setdefault(group, collections.Counter())
        t["folders"] += 1
        t["same"] += r["same"]
        t["rows_both"] += r["rows_both"]
        t["pilot_only"] += len(r["rows_pilot_only"])
        t["ours_only"] += len(r["rows_ours_only"])
        t["status_same"] += r["status_same"]
        t["status_differ"] += len(r["status_differ"])
        field_totals.setdefault(group, collections.Counter()).update(r["fields"])
        if not r["same"] and (args.verbose or not r["syntax"]):
            print(f"{Path(r['folder']).name}: pilot_only {r['rows_pilot_only'][:3]} ours_only {r['rows_ours_only'][:3]} "
                  f"status_differ {r['status_differ'][:2]} fields {r['fields']}")
            for k, v in r["examples"].items():
                print(f"    {k}: {v}")
    print("| フォルダ | 数 | 表が同じ | 両方にある行 | Pilot だけ | 自作だけ | 状態が同じ | 状態が違う |")
    print("|---|---|---|---|---|---|---|---|")
    for group, t in sorted(totals.items()):
        print(f"| {group} | {t['folders']} | {t['same']} | {t['rows_both']} | {t['pilot_only']} | {t['ours_only']} | "
              f"{t['status_same']} | {t['status_differ']} |")
    for group, c in sorted(field_totals.items()):
        print(f"違う欄（{group}）: {dict(c.most_common())}")
    if args.out:
        args.out.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
