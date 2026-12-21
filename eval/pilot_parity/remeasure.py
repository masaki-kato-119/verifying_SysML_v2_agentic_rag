"""7 つのコーパスを、今の自作チェッカーで測り直し、前の結果と並べる（Pilot の正解ラベルは作り直さない）。

Pilot の版が変わっていなければ、正解ラベルは各コーパスの labels_0631/pilot（0.63.1）をそのまま使う。
自作の結果を <コーパス>/labels_<tag>/local に作り、Pilot のラベルを labels_<tag>/pilot に写して compare.py で比べる。
結果は results_<tag>/<コーパス>/ と results_<tag>/SUMMARY.md（前の結果 = 0.63.1 の結果との差つき）。

    .venv\\Scripts\\python.exe -I eval/pilot_parity/remeasure.py --tag f1a
    .venv\\Scripts\\python.exe -I eval/pilot_parity/remeasure.py --tag f1a --only heldout2,heldout4 --base f1a

--base はくらべる前の結果（既定 0631 = results_0631/<コーパス>_0631。それ以外は results_<base>/<コーパス>）。
--compare-only は自作の検証をせず、作ってある labels_<tag> で比べ直す。
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent

# name: (corpus, 0.63.1 の正解ラベルのフォルダ, 自作の結果の作り方)
CORPORA: dict[str, tuple[Path, Path, str]] = {
    "dev": (HERE / "corpus", HERE / "labels_0631", "units"),
    "xpect": (HERE / "corpus_063", HERE / "labels_x0631", "units"),
    "heldout": (HERE / "heldout" / "corpus", HERE / "heldout" / "labels_0631", "units"),
    "folders": (HERE / "folders" / "corpus", HERE / "folders" / "labels_0631", "folders"),
    "heldout2": (HERE / "heldout2" / "corpus", HERE / "heldout2" / "labels_0631", "folders"),
    "heldout3": (HERE / "heldout3" / "corpus", HERE / "heldout3" / "labels_0631", "folders"),
    "heldout4": (HERE / "heldout4" / "corpus", HERE / "heldout4" / "labels_0631", "folders"),
}


def labels_dir(name: str, tag: str) -> Path:
    corpus, pilot_labels, _ = CORPORA[name]
    return pilot_labels.parent / f"labels_{'x' if name == 'xpect' else ''}{tag}"


def run_local(name: str, tag: str) -> float:
    corpus, pilot_labels, kind = CORPORA[name]
    labels = labels_dir(name, tag)
    if labels.exists():
        shutil.rmtree(labels)
    shutil.copytree(pilot_labels / "pilot", labels / "pilot")
    start = time.time()
    if kind == "units":
        cmd = [sys.executable, "-I", str(HERE / "run_local.py"), "--corpus", str(corpus), "--out", str(labels / "local")]
    else:
        cmd = [sys.executable, "-I", str(HERE / "run_local_folders.py"), "--root", corpus.parent.name,
               "--out", str(labels / "local")]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)
    return time.time() - start


def compare(name: str, tag: str) -> Path:
    corpus, _, _ = CORPORA[name]
    out = HERE / f"results_{tag}" / name
    subprocess.run([sys.executable, "-I", str(HERE / "compare.py"), "--corpus", str(corpus), "--labels",
                    str(labels_dir(name, tag)), "--out", str(out)], check=True, stdout=subprocess.DEVNULL)
    return out


def metrics(result: Path) -> dict:
    """主な指標。no_syntax は Pilot に構文エラーの無い unit だけ（RESULTS.md の見出しの値）。"""
    units = json.loads((result / "units.json").read_text(encoding="utf-8"))
    summary = json.loads((result / "summary.json").read_text(encoding="utf-8"))

    def block(rows: list[dict]) -> dict:
        p = sum(r["pilot_n"] for r in rows)
        l_ = sum(r["local_n"] for r in rows)
        m = sum(r["matched"] for r in rows)
        return {"units": len(rows), "recall": m / p if p else None, "precision": m / l_ if l_ else None,
                "missed": sum(r["verdict"] == "missed" for r in rows),
                "false_alarm": sum(r["verdict"] == "false_alarm" for r in rows),
                "crash": sum(r["verdict"] == "local_crash" for r in rows)}

    def has_syntax(r: dict) -> bool:
        return any(k[1] == "syntax" for k in r["pilot_keys"])

    out = {"all": block(units), "no_syntax": block([r for r in units if not has_syntax(r)]),
           "syntax": block([r for r in units if has_syntax(r)])}
    out["after_syntax"] = after_syntax(units)
    if "xpect" in summary:
        x = summary["xpect"]
        out["xpect"] = {"same_place": x["pilot_same_place"], "local": x["local_same_kind_line"]}
    first = summary.get("syntax_first_error")
    if first:
        out["first_syntax"] = {"units": first["units"], "hit": first["hit"]}
    return out


def after_syntax(units: list[dict]) -> dict:
    """Pilot に構文エラーのある unit で、最初の構文エラーの行より後ろの意味の指摘（構文の種類を除く）の一致。
    BASELINE.md の「構文エラーのあと」と同じ数え方（同じ行・同じ種類）。"""
    tp = fp = fn = 0
    for r in units:
        syntax_lines = [k[0] for k in r["pilot_keys"] if k[1] == "syntax" and k[0] is not None]
        if not syntax_lines:
            continue
        first = min(syntax_lines)
        pk = {tuple(k) for k in r["pilot_keys"] if k[1] != "syntax" and k[0] is not None and k[0] > first}
        lk = {tuple(k) for k in r["local_keys"] if k[1] != "syntax" and k[0] is not None and k[0] > first}
        tp += len(pk & lk - {k for k in pk if k[1] == "other"})
        fp += len(lk - pk)
        fn += len(pk - lk)
    return {"tp": tp, "fp": fp, "fn": fn, "precision": tp / (tp + fp) if tp + fp else None,
            "recall": tp / (tp + fn) if tp + fn else None}


def unit_changes(old: Path, new: Path) -> list[dict]:
    """自作の指摘（行 + 種類）が変わった unit と、一致の数の増減。"""
    o = {u["id"]: u for u in json.loads((old / "units.json").read_text(encoding="utf-8"))}
    n = {u["id"]: u for u in json.loads((new / "units.json").read_text(encoding="utf-8"))}
    rows = []
    for uid in sorted(set(o) | set(n)):
        a, b = o.get(uid), n.get(uid)
        if a is None or b is None:
            rows.append({"id": uid, "note": "only in " + ("new" if a is None else "old")})
            continue
        ka = sorted(map(tuple, a["local_keys"]), key=str)
        kb = sorted(map(tuple, b["local_keys"]), key=str)
        if ka != kb or a["verdict"] != b["verdict"]:
            rows.append({"id": uid, "verdict": f"{a['verdict']} -> {b['verdict']}", "matched": b["matched"] - a["matched"],
                         "local_n": b["local_n"] - a["local_n"],
                         "added": [k for k in kb if k not in ka][:8], "removed": [k for k in ka if k not in kb][:8]})
    return rows


def pct(x: float | None) -> str:
    return "—" if x is None else f"{100 * x:.1f}%"


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--tag", required=True)
    ap.add_argument("--only", default=",".join(CORPORA))
    ap.add_argument("--base", default="0631")
    ap.add_argument("--compare-only", action="store_true")
    args = ap.parse_args()
    names = [x for x in args.only.split(",") if x]
    root = HERE / f"results_{args.tag}"
    root.mkdir(parents=True, exist_ok=True)
    lines = [f"# 測り直し（{args.tag}、くらべる前の結果: {args.base}）", "",
             "行 + 種類の再現率 / 適合率。no_syntax は Pilot に構文エラーの無い unit。見逃し・誤検出は unit の数。", "",
             "構文エラーの後ろは、Pilot の最初の構文エラーより後ろの行の意味の指摘の適合率 / 再現率。", "",
             "| コーパス | unit | 全体 前 | 全体 今 | 構文エラー無し 前 | 構文エラー無し 今 | 構文エラーの後ろ 前 | 構文エラーの後ろ 今 | 見逃し 前→今 | 誤検出 前→今 | 変わった unit |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    details: dict[str, list[dict]] = {}
    for name in names:
        took = 0.0 if args.compare_only else run_local(name, args.tag)
        new = compare(name, args.tag)
        old = HERE / "results_0631" / f"{name}_0631" if args.base == "0631" else HERE / f"results_{args.base}" / name
        a, b = metrics(old), metrics(new)
        changes = unit_changes(old, new)
        details[name] = changes
        (new / "metrics.json").write_text(json.dumps({"before": a, "now": b}, ensure_ascii=False, indent=1), encoding="utf-8")
        lines.append(f"| {name} | {b['all']['units']} | {pct(a['all']['recall'])} / {pct(a['all']['precision'])} | "
                     f"{pct(b['all']['recall'])} / {pct(b['all']['precision'])} | "
                     f"{pct(a['no_syntax']['recall'])} / {pct(a['no_syntax']['precision'])} | "
                     f"{pct(b['no_syntax']['recall'])} / {pct(b['no_syntax']['precision'])} | "
                     f"{pct(a['after_syntax']['precision'])} / {pct(a['after_syntax']['recall'])} | "
                     f"{pct(b['after_syntax']['precision'])} / {pct(b['after_syntax']['recall'])} | "
                     f"{a['all']['missed']}→{b['all']['missed']} | {a['all']['false_alarm']}→{b['all']['false_alarm']} | {len(changes)} |")
        extra = ""
        if "xpect" in b:
            extra += f" xpect {a['xpect']['local']}→{b['xpect']['local']} / {b['xpect']['same_place']}"
        if "first_syntax" in b:
            extra += f" first syntax {a['first_syntax']['hit']}→{b['first_syntax']['hit']} / {b['first_syntax']['units']}"
        print(f"{name}: {len(changes)} changed units, {took:.0f}s{extra}", flush=True)
    (root / "SUMMARY.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (root / "changes.json").write_text(json.dumps(details, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\n".join(lines[6:]))


if __name__ == "__main__":
    main()
