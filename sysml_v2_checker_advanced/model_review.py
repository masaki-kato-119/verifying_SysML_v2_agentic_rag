"""書く → 検証 → 直すの流れの「検証」（2026-12-24、MODELING_FEATURE_PLAN.md の F4。MCP の review_sysml_model）。

モデルのフォルダを、チェッカーと Pilot（任意。pilot_client.py）で検証し、LLM が直しやすい形にまとめる。

- 同じ直し方の指摘は 1 つにまとめ、場所（ファイル・行・ソース）を並べる。直す順（構文 → 参照・型 → 設計）に並べる。
- 構文エラーがあると、Pilot はその後ろを読まないので、解決できないというエラーが連鎖する。構文エラーのある間は、
  Pilot だけが出したほかのエラーは数だけ返す（チェッカーはエラー回復で読むので、チェッカーも出したものは返す）。
- 往復（呼び出し）ごとの記録をフォルダの .sysml_review.json に残し、止める条件を判定する:
  エラーと設計の指摘が 0（clean）、往復の上限（max_rounds）、同じ指摘が減らない（stalled）、
  エラーは 0 で設計の指摘だけが残って変わらない（design_only）。
- LLM は呼ばない。書くのも直すのもクライアントの LLM。
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from . import library_index
from .design_checks import design_findings
from .model_files import OtherFiles, declared_names, parse_other_file
from .requirement_trace import unit_from_text
from .syntax_hints import hint_for_error

RECORD_NAME = ".sysml_review.json"
DEFAULT_MAX_ROUNDS = 6
MAX_PROBLEMS = 40  # 返す指摘のまとまりの上限（超えた分は数だけ）
MAX_PLACES = 20  # 1 つのまとまりに並べる場所の上限
STALLED_ROUNDS = 2  # 前の往復の指摘が 1 つも減らない往復がこれだけ続いたら止める

KINDS = ("syntax", "model", "design", "checker_only")  # 直す順

DESIGN_ADVICE = {
    "verify_literal": "検証ケースの判定が、要求の値をリテラルで書き直している。要求の属性（`x.mass <= massReq.massLimit`）と"
                      "比べる。",
    "exhibit_unbound": "`exhibit state` で、状態機械のガードが使う入力を結んでいないので、遷移の条件が決まらない。"
                       "`exhibit state s : S { in attribute :>> 入力 = 部品.属性; }` と結ぶ。",
    "boundary_bypass": "外部の部品と、システムの内部の部品のポートを直接つないでいる。システムの部品定義に境界のポートを置き、"
                       "外部とはそのポートをつなぎ、内部へは `bind 境界のポート = 部品.ポート;` で渡す。",
    "inherited_name": "継承した名前（start・done・result など）を新しい要素の名前に使っている。別の名前にする"
                      "（例: isDone、taskResult）。",
}
_BARE_IMPORT = re.compile(r"^import\b")
_BARE_IMPORT_HINT = "import には可視性が必須。`private import X::*;` と書く（ほかのファイルへ再公開するときだけ `public import`）"
_UNRESOLVED_HINT = ("名前が無いか、このファイルで import されていない。lookup_sysml_name で確かめ、このファイルに "
                    "`private import パッケージ::*;` を書く（import はファイルごと）か、修飾名で書く")
_POSITION = re.compile(r"\s*\(line \d+, column \d+\)")
_IMPORTED = re.compile(r"^\s*(?:(?:public|private|protected)\s+)?import\s+(?:all\s+)?([\w:']+?)::\*", re.M)
_UNRESOLVED = re.compile(r"^Couldn't resolve reference to (\w+) '(.+?)'\.")


@dataclass
class Finding:
    kind: str
    file: str
    line: Optional[int]
    source: str
    message: str
    hint: Optional[str] = None
    general_hint: Optional[str] = None  # ほかに案内が無いときだけ使う、一般的な案内
    found_by: List[str] = field(default_factory=list)
    provisional: bool = False
    confidence: Optional[float] = None
    rule: Optional[str] = None

    @property
    def signature(self) -> str:
        # 行番号は、上の行を直すとずれるので使わない
        return f"{self.file}|{self.kind}|{self.source}|{self.message}"


@dataclass
class ModelFile:
    name: str  # フォルダからの相対パス
    text: str
    ast: Optional[dict]
    broken: bool  # 構文エラーがある

    @property
    def lines(self) -> List[str]:
        return self.text.splitlines()


def load_folder(directory: Path) -> List[ModelFile]:
    out = []
    for path in sorted(directory.rglob("*.sysml")):
        text = path.read_text(encoding="utf-8-sig")
        ast, errors = parse_other_file(text)
        out.append(ModelFile(path.relative_to(directory).as_posix(), text, ast, bool(errors)))
    return out


def _others(files: Sequence[ModelFile], target: ModelFile) -> OtherFiles:
    """target 以外のファイル（lint_sysml_file に directory を渡したときと同じ。パースは 1 回で済ませる）。"""
    rest = [f for f in files if f is not target]
    return OtherFiles(asts=[f.ast for f in rest if f.ast is not None],
                      loaded=[f.name for f in rest if f.ast is not None],
                      partial=[f.name for f in rest if f.ast is not None and f.broken],
                      unparsable=[f.name for f in rest if f.ast is None])


def _source(lines: Sequence[str], line: Optional[int]) -> str:
    return lines[line - 1].strip()[:200] if line and 1 <= line <= len(lines) else ""


def _checker_findings(files: Sequence[ModelFile], lint: Callable[[str, OtherFiles], Dict[str, Any]]
                      ) -> Tuple[List[Finding], List[Dict[str, Any]]]:
    """lint のエラーと、要求の追跡の案内（満たす要素・検証の無い要求。info）。"""
    out: List[Finding] = []
    requirements: List[Dict[str, Any]] = []
    for file in files:
        for issue in lint(file.text, _others(files, file))["issues"]:
            if issue.get("rule") == "_check_requirement_trace":
                requirements.append({"file": file.name, "line": issue.get("line"), "message": issue["message"]})
            if issue.get("severity") != "error":
                continue
            line = issue.get("line")
            source = _source(file.lines, line)
            syntax = bool(issue.get("syntax_error"))
            hint = issue.get("hint")
            if hint is None and syntax and _BARE_IMPORT.match(source):
                hint = _BARE_IMPORT_HINT
            confidence = (issue.get("confidence") or {}).get("value_without_syntax_errors")
            out.append(Finding("syntax" if syntax else "model", file.name, line, source,
                               _POSITION.sub("", issue["message"]), hint, None,
                               ["checker"], bool(issue.get("after_syntax_error")), confidence, issue.get("rule")))
    return out, requirements


def _packages(file: ModelFile) -> List[Dict]:
    """最上位のパッケージ（1 つだけのファイルは、AST の根がそのパッケージ）。"""
    ast = file.ast or {}
    tops = [ast] if ast.get("type") == "package" else ast.get("children") or []
    return [p for p in tops if isinstance(p, dict) and p.get("type") == "package" and p.get("name")]


def _declaring_packages(files: Sequence[ModelFile]) -> Dict[str, List[str]]:
    """最上位のパッケージの直下の名前 → パッケージの名前（import の案内用）。"""
    out: Dict[str, List[str]] = {}
    for file in files:
        for package in _packages(file):
            for child in package.get("children") or []:
                name = child.get("name") if isinstance(child, dict) else None
                if isinstance(name, str) and package["name"] not in out.setdefault(name, []):
                    out[name].append(package["name"])
    return out


def _import_hint(message: str, declared: Dict[str, List[str]], own_packages: Sequence[str]) -> Optional[str]:
    """解決できない名前がモデルのほかのファイルか標準ライブラリにあれば、その import の書き方。"""
    m = _UNRESOLVED.match(message)
    if not m:
        return None
    name = m.group(2)
    if "::" in name:
        near = library_index.suggest(name) if library_index.resolve_qualified_name(name) is False else []
        return f"`{name}` は標準ライブラリに無い。近い名前: {'、'.join(near)}" if near else None
    elsewhere = [p for p in declared.get(name, []) if p not in own_packages]
    if elsewhere:
        return (f"このモデルのパッケージ {elsewhere[0]} にある。`private import {elsewhere[0]}::*;` をこのファイルに書く"
                "（そのファイルに構文エラーがあれば、先にそれを直す）")
    packages = library_index.packages_defining(name)
    return (f"標準ライブラリの {'・'.join(packages)} にある。`private import {packages[0]}::*;` をこのファイルに書く"
            "（import はファイルごと）") if packages else None


def _pilot_findings(result: Dict[str, Any], files: Sequence[ModelFile]) -> List[Finding]:
    lines = {f.name: f.lines for f in files}
    declared = _declaring_packages(files)
    packages = {f.name: [p["name"] for p in _packages(f)] for f in files}
    out = []
    for entry in result["files"]:
        name = str(entry.get("file")).replace("\\", "/")
        first = min((i.get("line") or 0 for i in entry.get("issues") or [] if i.get("syntax_error")), default=None)
        for issue in entry.get("issues") or []:
            if issue.get("severity") != "error":
                continue
            line, message = issue.get("line"), issue.get("message") or ""
            source = _source(lines.get(name, []), line)
            syntax = bool(issue.get("syntax_error"))
            if syntax:
                hint = hint_for_error(lines.get(name, []), line)
                if hint is None and _BARE_IMPORT.match(source):
                    hint = _BARE_IMPORT_HINT
            else:
                hint = _import_hint(message, declared, packages.get(name, []))
            general = _UNRESOLVED_HINT if _UNRESOLVED.match(message) else issue.get("hint")
            out.append(Finding("syntax" if syntax else "model", name, line, source, message, hint, general, ["pilot"],
                               first is not None and not syntax and (line or 0) > first))
    return out


def _is_root(message: str) -> bool:
    return message.startswith(("Couldn't resolve reference", "Cannot identify flow end"))


def _cascade_names(files: Sequence[ModelFile]) -> Callable[[Finding], bool]:
    """構文エラーのあるモデルで、「名前が解決できない」が構文エラーの連鎖とみられるか。

    モデルのどこかで宣言されている名前か、そのファイルが import しているライブラリのパッケージにある名前なら、
    構文エラー（壊れた import など）を直せば解決する見込みが高い。どこにも無い名前は、本当の誤り。"""
    declared = declared_names([f.ast for f in files if f.ast is not None])
    visible: Dict[str, set] = {}
    for f in files:
        members = visible.setdefault(f.name, set())
        for package in _IMPORTED.findall(f.text):
            members.update(library_index.package_members(package) or {})

    def test(finding: Finding) -> bool:
        m = _UNRESOLVED.match(finding.message)
        name = m.group(2).split("::")[-1] if m else None
        return name is not None and (name in declared or name in visible.get(finding.file, ()))

    return test


def merge(checker: List[Finding], pilot: Optional[List[Finding]], files: Sequence[ModelFile] = ()
          ) -> Tuple[List[Finding], int]:
    """2 つの検証の指摘をまとめる。戻り値は (指摘, 連鎖とみて数だけにしたエラーの数)。

    Pilot があるときは Pilot が正。同じファイル・行のチェッカーの指摘は、Pilot の指摘に文面と案内を足す。
    チェッカーだけの指摘は checker_only（参考）にする。ただし Pilot に構文エラーがあるあいだは、
    Pilot が読めていない所の指摘かもしれないので model のまま返す（provisional）。"""
    base = checker if pilot is None else pilot
    broken = any(f.kind == "syntax" for f in base)
    from_syntax = _cascade_names(files) if broken else (lambda f: False)
    by_line: Dict[Tuple[str, Optional[int]], List[Finding]] = {}
    for f in checker:
        by_line.setdefault((f.file, f.line), []).append(f)
    # 名前が解決できない行の「型の種類が違う」などは、その連鎖
    root_lines = {(f.file, f.line) for f in base if f.kind == "model" and _is_root(f.message)}

    def follows(f: Finding) -> bool:
        return f.kind == "model" and (from_syntax(f) or ((f.file, f.line) in root_lines and not _is_root(f.message)))

    if pilot is None:
        kept = [f for f in checker if not follows(f)]
        return kept, len(checker) - len(kept)

    used = set()
    out, cascade = [], 0
    for f in pilot:
        same = [c for c in by_line.get((f.file, f.line), []) if c.kind == f.kind]
        used.update(id(c) for c in same)
        if follows(f):
            cascade += 1
            continue
        own = same[0] if same else None
        # チェッカーの文面は、直し方まで書いてあることが多い（Pilot の文面に「: 」か「. 」で続く）
        advice = own.hint or (own.message if f.kind == "model" and len(own.message) > len(f.message) + 10 else None
                              ) if own else None
        if broken and f.kind == "model" and not advice and (own is None or f.provisional):
            cascade += 1
            continue
        if own:
            f.found_by, f.confidence = ["pilot", "checker"], own.confidence
        f.hint = f.hint or advice or f.general_hint
        out.append(f)
    for c in checker:
        if id(c) in used:
            continue
        if not broken:
            c.kind = "checker_only"
        elif from_syntax(c):
            continue  # Pilot の件数に入っているか、直せば消えるもの
        else:
            c.provisional = True
        out.append(c)
    return out, cascade


def _design(files: Sequence[ModelFile]) -> List[Finding]:
    units = [unit_from_text(f.name, f.text) for f in files]
    lines = {f.name: f.lines for f in files}
    ranges = {u.path: u.ranges for u in units}
    out = []
    for d in design_findings([(u.path, u.ast) for u in units]):
        line = (ranges[d.file].get(id(d.node)) or {}).get("start_line")
        out.append(Finding("design", d.file, line, _source(lines[d.file], line), f"{d.rule}: {d.where}",
                           DESIGN_ADVICE[d.rule], None, ["checker"], rule=d.rule))
    return out


def group(findings: Sequence[Finding], max_problems: int = MAX_PROBLEMS) -> Tuple[List[Dict[str, Any]], int]:
    """同じ直し方の指摘を 1 つにまとめ、直す順に並べる。戻り値は (まとまり, 省いたまとまりの数)。"""
    groups: Dict[Tuple, Dict[str, Any]] = {}
    for f in findings:
        by_hint = f.kind in ("syntax", "design") and f.hint
        key = (f.kind, f.hint if by_hint else f.message)
        entry = groups.get(key)
        if entry is None:
            entry = groups[key] = {"kind": f.kind, "message": f.message, "hint": f.hint, "found_by": [],
                                   "count": 0, "provisional": True, "places": []}
            if f.confidence is not None and "pilot" not in f.found_by:
                entry["confidence"] = f.confidence
        entry["found_by"] = [s for s in ("pilot", "checker") if s in entry["found_by"] or s in f.found_by]
        entry["count"] += 1
        entry["provisional"] = entry["provisional"] and f.provisional
        place = {"file": f.file, "line": f.line, "source": f.source}
        if place not in entry["places"] and len(entry["places"]) < MAX_PLACES:
            if f.kind == "design":
                place["detail"] = f.message.split(": ", 1)[1]
            entry["places"].append(place)
    ordered = sorted(groups.values(), key=lambda g: (KINDS.index(g["kind"]), g["provisional"]))
    for g in ordered:
        if g["hint"] is None:
            del g["hint"]
        if not g["provisional"]:
            del g["provisional"]
    return ordered[:max_problems], max(0, len(ordered) - max_problems)


# ---------------------------------------------------------------- 往復の記録

def _digest(files: Sequence[ModelFile]) -> str:
    h = hashlib.sha256()
    for f in files:
        h.update(f"{f.name}\0{f.text}\0".encode("utf-8"))
    return h.hexdigest()[:16]


def _load_record(path: Path) -> Dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"rounds": []}
    return data if isinstance(data, dict) and isinstance(data.get("rounds"), list) else {"rounds": []}


def _decide(rounds: List[Dict[str, Any]], max_rounds: int) -> Tuple[str, Optional[str]]:
    now = rounds[-1]
    if now["errors"] == 0 and now["design"] == 0:
        return "done", "clean"
    if now["errors"] == 0 and now["unchanged"] >= 1:
        return "stop", "design_only"
    if now["unchanged"] >= STALLED_ROUNDS:
        return "stop", "stalled"
    if len(rounds) >= max_rounds:
        return "stop", "max_rounds"
    return "continue", None


def _next_action(status: str, reason: Optional[str], problems: List[Dict[str, Any]], same_text: bool,
                 round_no: int, max_rounds: int) -> str:
    if reason == "clean":
        return ("エラーも設計の指摘もありません。requirements と、problems にあれば kind が checker_only のものは参考です（仕様が求めているものだけ直す。仕様に無い検証は足さなくてよい）。"
                "ここで終わってください。")
    if reason == "design_only":
        return "エラーはありません。残っている設計の指摘が意図どおりかを利用者に伝えて、終わってください。"
    if reason == "stalled":
        return ("同じ指摘が続けて残っています。同じ直し方を繰り返さず、止めてください。残っている指摘と、試したことを"
                "利用者に伝えてください。")
    if reason == "max_rounds":
        return f"往復の上限（{max_rounds} 回）に達しました。止めて、残っている指摘を利用者に伝えてください。"
    if same_text:
        return "前の呼び出しからファイルが変わっていません。problems を直してファイルに書いてから、もう一度呼んでください。"
    kinds = {p["kind"] for p in problems}
    if "syntax" in kinds:
        head = "まず kind が syntax の指摘を、並んでいる場所すべてと、同じ書き方をしたほかの所で直してください（ほかのエラーの多くはその連鎖です）。続けて model と design を直します。"
    elif "model" in kinds:
        head = "kind が model の指摘を直してください。続けて design を直します。"
    else:
        head = "エラーはありません。design の指摘を直すか、意図どおりならそのままにしてください。"
    return (f"{head}名前や型は推測せず lookup_sysml_name で確かめ、書き方に迷ったら get_sysml_writing_guide を見てください。"
            f"仕様の内容を削って直さないでください。直したら、もう一度 review_sysml_model を呼びます（{round_no} / {max_rounds} 回目）。")


def review_folder(directory: str, lint: Callable[[str, OtherFiles], Dict[str, Any]], pilot: Any = None,
                  start: bool = False, max_rounds: int = DEFAULT_MAX_ROUNDS) -> Dict[str, Any]:
    """フォルダのモデルを検証し、指摘・往復の状態・次にすることを返す（MCP の review_sysml_model の本体）。

    lint(テキスト, ほかのファイル) は lint_sysml_file と同じ結果を返す関数、pilot は PilotClient（無ければ None）。"""
    from .pilot_client import PilotError

    root = Path(directory).resolve()
    files = load_folder(root)
    if not files:
        return {"success": False, "error": f"フォルダ '{directory}' に .sysml ファイルがありません"}

    notes = []
    pilot_findings: Optional[List[Finding]] = None
    pilot_state: Dict[str, Any] = {"used": False}
    if pilot is None:
        pilot_state["reason"] = "設定がありません（SYSML_PILOT_MCP）。チェッカーだけで検証しました"
    else:
        try:
            raw = pilot.validate_folder(str(root))
            pilot_findings = _pilot_findings(raw, files)
            pilot_state = {"used": True}
            if raw.get("hiddenFiles"):
                notes.append("最上位のパッケージの名前が標準ライブラリと同じなので、ほかのファイルから見えないファイルがあります: "
                             + "、".join(raw["hiddenFiles"]) + "。パッケージの名前を変えてください。")
        except PilotError as error:
            pilot_state["reason"] = f"{error}。チェッカーだけで検証しました"

    checker_findings, requirements = _checker_findings(files, lint)
    findings, cascade = merge(checker_findings, pilot_findings, files)
    design = _design(files)
    findings += design
    problems, omitted = group(findings)
    errors = [f for f in findings if f.kind in ("syntax", "model")]
    if cascade:
        notes.append(f"ほかのエラーの連鎖とみられるエラーが、ほかに {cascade} 件あります（上の指摘を直すと、消えるか、詳しく出ます）。")
    if omitted:
        notes.append(f"指摘のまとまりを、ほかに {omitted} 個省きました。")

    path = root / RECORD_NAME
    record = _load_record(path)
    rounds = record["rounds"]
    digest = _digest(files)
    if start or (rounds and rounds[-1].get("status") == "done" and rounds[-1].get("digest") != digest):
        rounds = []
    if rounds:
        max_rounds = record.get("max_rounds") or max_rounds
    same_text = bool(rounds) and rounds[-1].get("digest") == digest
    signatures = sorted({f.signature for f in errors + design})
    if same_text:
        rounds.pop()  # 直していない呼び出しは往復に数えない
    previous = rounds[-1] if rounds else None
    now: Dict[str, Any] = {
        "round": len(rounds) + 1,
        "time": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "digest": digest,
        "syntax": sum(1 for f in errors if f.kind == "syntax"),
        "errors": len(errors) + cascade,
        "design": len(design),
        "fixed": len(set(previous["signatures"]) - set(signatures)) if previous else 0,
        "unchanged": 0,
    }
    if previous and previous["signatures"] and now["fixed"] == 0:
        now["unchanged"] = previous["unchanged"] + 1
    rounds.append(now)
    status, reason = _decide(rounds, max_rounds)
    now["status"], now["signatures"] = status, signatures
    try:
        path.write_text(json.dumps({"max_rounds": max_rounds, "rounds": rounds}, ensure_ascii=False, indent=1),
                        encoding="utf-8")
    except OSError as error:
        notes.append(f"往復の記録（{RECORD_NAME}）を書けませんでした: {error}。往復の数と止める条件は判定できません。")

    result: Dict[str, Any] = {
        "success": True,
        "error": None,
        "status": status,
        "stop_reason": reason,
        "next_action": _next_action(status, reason, problems, same_text, now["round"], max_rounds),
        "round": now["round"],
        "max_rounds": max_rounds,
        "summary": {"files": len(files), "errors": now["errors"], "syntax_errors": now["syntax"],
                    "design": now["design"], "fixed_since_last": now["fixed"]},
        "problems": problems,
        "requirements": requirements[:MAX_PROBLEMS],
        "pilot": pilot_state,
        "history": [{k: r[k] for k in ("round", "errors", "syntax", "design")} for r in rounds],
        "directory": str(root),
    }
    if notes:
        result["note"] = "".join(notes)
    return result


# ---------------------------------------------------------------- 名前を確かめる

def lookup_name(name: str, directory: Optional[str] = None, limit: int = 10) -> Dict[str, Any]:
    """名前が標準ライブラリかモデルのフォルダにあるか（MCP の lookup_sysml_name の本体）。"""
    bare = library_index._unquote(name.strip().split("::")[-1])
    matches: List[Dict[str, Any]] = []
    if "::" in name:
        found = library_index.resolve_qualified_name(name)
        if found:
            matches.append({"qname": name.strip(), "kind": library_index.member_kind(name) or "package", "library": True})
        similar = library_index.suggest(name) if found is False else []
    else:
        if library_index.is_library_package(name):
            matches.append({"qname": name.strip(), "kind": "package", "library": True})
        for package in library_index.packages_defining(name, 2):
            qname = f"{package}::{library_index._quote_if_needed(bare)}"
            matches.append({"qname": qname, "kind": library_index.member_kind(qname), "library": True,
                            "import": f"private import {package}::*;"})
        similar = []
    names = set()
    if directory:
        for file in load_folder(Path(directory).resolve()):
            for entry in _declarations(file):
                names.add(entry["name"])
                if entry["name"] == bare and ("::" not in name or entry["qname"].endswith(
                        "::".join(library_index._split(name)))):
                    matches.append({k: entry[k] for k in ("qname", "kind", "file", "line")} | {"library": False})
    if not matches and not similar:
        similar = library_index.similar_names(bare, extra=sorted(names))
    return {"success": True, "error": None, "name": name, "found": bool(matches), "matches": matches[:limit],
            "similar": similar}


def _declarations(file: ModelFile) -> List[Dict[str, Any]]:
    """ファイルの名前のある定義・使用（修飾名・種類・行）。"""
    unit = unit_from_text(file.name, file.text)
    out: List[Dict[str, Any]] = []

    def walk(node: Any, owner: Tuple[str, ...]) -> None:
        if isinstance(node, list):
            for child in node:
                walk(child, owner)
            return
        if not isinstance(node, dict):
            return
        name = node.get("name")
        path = owner
        if isinstance(name, str) and name and isinstance(node.get("type"), str):
            path = owner + (name,)
            out.append({"name": name, "qname": "::".join(path), "kind": node["type"].replace("_", " "),
                        "file": file.name, "line": (unit.ranges.get(id(node)) or {}).get("start_line")})
        walk(node.get("children"), path)

    walk(unit.ast, ())
    return out
