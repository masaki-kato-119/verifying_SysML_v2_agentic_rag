"""生成の評価（F2）の測り方: 課題の読み込み、仕様の網羅、意味の誤りの数、チェッカーの指摘。

どれも、生成されたフォルダの .sysml を自作チェッカーのエラー回復つきのパース（`lint_text_with_locations(...,
recover=True)`）で読んだ AST から数える。構文エラーがあっても、回復で読めた部分は数える。
Pilot の検証は別のプロセス（Pilot の venv。`pilot_validate.py`）で行う。
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterator

HERE = Path(__file__).resolve().parent
TASKS = HERE / "tasks"


# ---------------------------------------------------------------- 課題

@dataclass
class Task:
    id: str
    title: str
    size: str
    split: str
    spec: str
    checks: dict = field(default_factory=dict)


def load_task(path: Path) -> Task:
    text = path.read_text(encoding="utf-8")
    head, rest = text.split("\n## 課題\n", 1)
    spec, checks = rest.split("\n## 網羅のチェック\n", 1)
    meta = dict(re.findall(r"^- (規模|区分|出どころ): (.+)$", head, flags=re.M))
    tid, title = head.splitlines()[0][2:].split(": ", 1)
    block = re.search(r"```json\n(.*?)\n```", checks, flags=re.S)
    return Task(id=tid, title=title, size=meta["規模"], split=meta["区分"], spec=spec.strip(),
                checks=json.loads(block.group(1)))


def load_tasks(split: str = "all", ids: list[str] | None = None) -> list[Task]:
    tasks = [load_task(p) for p in sorted(TASKS.glob("*.md"))]
    if ids:
        tasks = [t for t in tasks if t.id in ids]
    if split != "all":
        tasks = [t for t in tasks if t.split == split]
    return tasks


# ---------------------------------------------------------------- AST

def parse_folder(folder: Path) -> list[tuple[str, dict]]:
    """フォルダの .sysml をエラー回復つきでパースする（ファイル名, AST）。構文エラーのあるファイルは、
    ANTLR のエラー回復で読めた部分の木（MCP の lint が検査するのと同じ木）。"""
    from sysml_v2_checker_advanced.antlr_transformer import (
        parse_sysml_with_semantic_model_recovering,
    )

    out = []
    for path in sorted(folder.glob("*.sysml")):
        ast, _, _ = parse_sysml_with_semantic_model_recovering(path.read_text(encoding="utf-8"))
        out.append((path.name, ast))
    return out


def nodes(tree: Any) -> Iterator[dict]:
    """AST の型付きの節点をすべて（深さ優先）。"""
    if isinstance(tree, dict):
        if isinstance(tree.get("type"), str):
            yield tree
        for value in tree.values():
            yield from nodes(value)
    elif isinstance(tree, list):
        for value in tree:
            yield from nodes(value)


def all_nodes(asts: list[tuple[str, dict]]) -> list[dict]:
    return [n for _, ast in asts for n in nodes(ast)]


# ---------------------------------------------------------------- 仕様の網羅

# 名前を照らす節点の種類（グループ → AST の type）
NAME_KINDS = {
    "parts": ("part_def", "part_instance"),
    "external": ("part_def", "part_instance"),
    "attributes": ("attribute_usage", "attribute_def", "param"),
    "ports": ("port_def", "port_usage", "interface_def", "interface_usage"),
    "actions": ("action_def", "action_usage", "perform_action"),
    "states": ("state_usage",),
    "calc": ("calculation_def", "calculation_usage", "derived"),
}
# 計算の項目は、計算の定義・使用のほか、式で値を決める属性（`attribute totalMass = a + b;`）でもよい
COMPUTED = ("binary_expr", "function_call", "conditional_expr", "unary_expr")


def _has(node: dict, kinds: tuple[str, ...]) -> bool:
    return any(n.get("type") in kinds for n in nodes(node.get("children", [])))


def count_kinds(found: list[dict]) -> dict[str, int]:
    """網羅のチェックの「数」の項目。"""
    def n(*kinds):
        return sum(1 for x in found if x["type"] in kinds)

    reqs = [x for x in found if x["type"] in ("requirement_def", "requirement_usage")]
    usages = [x for x in reqs if x["type"] == "requirement_usage"]
    defs = [x for x in reqs if x["type"] == "requirement_def"]
    return {
        "interface_def": n("interface_def"),
        "interface_use": n("interface_usage", "connection_usage", "connect_usage"),
        "flow": n("flow_usage", "flow_stmt", "flow_short_stmt", "flow_from_stmt"),
        "perform": n("perform_action"),
        "transition": n("transition"),
        "succession": n("succession", "succession_usage", "then_stmt", "first_stmt"),
        "requirement": max(len(usages), len(defs)),
        "requirement_id": max(sum(1 for x in usages if x.get("shortName")), sum(1 for x in defs if x.get("shortName"))),
        "constraint": max(sum(1 for x in usages if _has(x, ("constraint_stmt", "assert_constraint_usage"))),
                          sum(1 for x in defs if _has(x, ("constraint_stmt", "assert_constraint_usage")))),
        "satisfy": n("satisfy_requirement_usage"),
        "verification": max(n("verification_case_def"), n("verification_case_usage")),
    }


def coverage(task: Task, found: list[dict]) -> dict:
    """課題のチェック項目のうち、モデルにあるもの。名前の項目は正規表現（大文字小文字を区別しない）。"""
    items: list[dict] = []
    for group, kinds in NAME_KINDS.items():
        names = [x.get("name") for x in found if isinstance(x.get("name"), str) and (
            x["type"] in kinds or ("derived" in kinds and x["type"] == "attribute_usage"
                                   and isinstance(x.get("value"), dict) and x["value"].get("type") in COMPUTED))]
        for label, rx in task.checks.get(group, {}).items():
            pattern = re.compile(rx, re.I)
            hit = next((name for name in names if pattern.search(name)), None)
            items.append({"group": group, "item": label, "ok": hit is not None, "by": hit})
    counts = count_kinds(found)
    for key, need in task.checks.get("counts", {}).items():
        items.append({"group": "counts", "item": f"{key} >= {need}", "ok": counts[key] >= need, "by": counts[key]})
    ok = sum(1 for i in items if i["ok"])
    return {"ok": ok, "total": len(items), "rate": ok / len(items) if items else None, "items": items}


# ---------------------------------------------------------------- 意味の誤り

# 前の評価（sysml_models/eval/RESULT_sonnet.md の R23〜R26）で、チェックリストが無いと残った 4 つの誤り
COMPARISONS = {"<", "<=", ">", ">=", "==", "!=", "==="}
LITERALS = {"literal", "quantity_literal"}
INHERITED_NAMES = {"start", "done", "result", "self", "that", "startShot", "endShot", "snapshots", "timeSlices"}


def _path(end: Any) -> list[str] | None:
    """接続の端の参照を名前の列にする（`a.b.c`・`a::b`）。"""
    if isinstance(end, dict):
        if end.get("segments"):
            return [s[0] for s in end["segments"]]
        for key in ("reference", "referenced_feature"):
            if isinstance(end.get(key), str):
                return _path(end[key])
        if isinstance(end.get("reference_subsetting"), dict):
            return _path(end["reference_subsetting"])
        return None
    if isinstance(end, str) and end:
        return [s for s in re.split(r"\.|::", end) if s]
    return None


def connection_ends(node: dict) -> list[list[str]]:
    t = node["type"]
    if t == "interface_usage":
        part = node.get("interface_part") or {}
        raw = [part.get("from_end"), part.get("to_end")] + list(part.get("ends") or [])
    elif t == "connect_usage":
        raw = [node.get("from_end"), node.get("to_end")] + list(node.get("ends") or [])
    elif t == "connection_usage":
        raw = [node.get("firstEnd"), node.get("thenEnd")] + list(node.get("ends") or [])
    elif t == "flow_usage":
        raw = [node.get("from_end"), node.get("to_end")]
    else:
        return []
    return [p for p in (_path(e) for e in raw) if p]


def _is_literal(expr: Any) -> bool:
    if not isinstance(expr, dict):
        return False
    if expr.get("type") in LITERALS:
        return True
    if expr.get("type") == "unary_expr":  # -5 [kg]
        return _is_literal(expr.get("operand") or expr.get("expression"))
    return False


# 名前を宣言する節点（`first start; then done;` の start・done や satisfy の名前は参照なので数えない）
DECLARING = {"param", "calc_parameter", "part_instance", "perform_action"}
REFERRING = {"satisfy_requirement_usage", "verify_requirement_usage"}


def _declares(node: dict) -> bool:
    t = node["type"]
    return t in DECLARING or (t.endswith("_usage") and t not in REFERRING)


def semantic_errors(asts: list[tuple[str, dict]]) -> dict:
    """4 つの意味の誤りを数える。各項目は (件数, 例)。

    - verify_literal: 検証ケースの判定が、比べる片方がリテラル（`agv.mass <= 250 [kg]`）。要求の属性か
      要求の呼び出しで判定していない（R23）。検証ケース 1 つにつき 1 件。
    - exhibit_unbound: `exhibit state` の型の状態定義で、遷移のガードが使う入力（`in` の属性・項目と、値を
      既定値も無い属性）を、exhibit で結んでいない（`in attribute :>> x = 部品.属性;` が無い。R24）。
      結ばれていない入力 1 つにつき 1 件。
    - boundary_bypass: 接続の端の深さが違い、深いほうが 3 段以上（`server.link` と `agv.controller.link`）。
      外部と内部の部品を直接つないでいて、システムの境界のポートを経ていない（R25）。接続 1 つにつき 1 件。
    - inherited_name: 継承した名前（`done`・`start`・`result` など）を、属性・パラメータ・部品などの名前に使った（R26）。
    """
    found = all_nodes(asts)
    out: dict[str, dict] = {}

    # R23
    examples = []
    for case in (x for x in found if x["type"] in ("verification_case_def", "verification_case_usage")):
        for expr in nodes(case.get("children", [])):
            if expr["type"] == "binary_expr" and expr.get("op") in COMPARISONS and (
                    _is_literal(expr.get("left")) or _is_literal(expr.get("right"))):
                examples.append(case.get("name"))
                break
    out["verify_literal"] = {"count": len(examples), "where": examples}

    # R24
    state_defs = {x.get("name"): x for x in found if x["type"] == "state_def" and x.get("name")}
    examples = []
    for exhibit in (x for x in found if x["type"] == "exhibit_state_usage"):
        target = state_defs.get(exhibit.get("type_name"))
        if target is None:
            continue
        # ガードが使う、状態定義の入力と、値も既定値も無い属性（`= 式`・`default 値` の属性はしきい値などの
        # 定数として除く）
        used = {ref.get("reference", "").replace("::", ".").split(".")[0]
                for tr in nodes(target.get("children", [])) if tr["type"] == "transition" and tr.get("guard")
                for ref in nodes(tr["guard"]) if ref["type"] == "name_ref"}
        inputs = [c.get("name") for c in target.get("children", [])
                  if c.get("type") in ("param", "attribute_usage") and c.get("name") in used
                  and (c.get("type") == "param" or (c.get("value") is None and c.get("defaultValue") is None))]
        bound = set()
        for c in exhibit.get("children", []):
            if c.get("value") is None and c.get("defaultValue") is None:
                continue
            bound.update(r.get("target") for r in c.get("redefines") or [])
            bound.add(c.get("name"))
        for name in inputs:
            if name not in bound:
                examples.append(f"{exhibit.get('name')}.{name}")
    out["exhibit_unbound"] = {"count": len(examples), "where": examples}

    # R25
    examples = []
    for conn in found:
        ends = connection_ends(conn)
        if len(ends) >= 2:
            depths = [len(p) for p in ends]
            if max(depths) >= 3 and max(depths) > min(depths):
                examples.append(" / ".join(".".join(p) for p in ends))
    out["boundary_bypass"] = {"count": len(examples), "where": examples}

    # R26
    examples = [f"{x['type']} {x['name']}" for x in found if x.get("name") in INHERITED_NAMES and _declares(x)]
    out["inherited_name"] = {"count": len(examples), "where": examples}

    out["total"] = sum(v["count"] for v in out.values())
    return out


# ---------------------------------------------------------------- チェッカー

def lint_in_process(path: Path, folder: Path) -> dict:
    from sysml_v2_checker_advanced import mcp_server

    return mcp_server.lint_sysml_file(str(path), str(folder))


def lint_over_stdio(command: str, folders: list[Path]) -> dict[str, dict]:
    """MCP のサーバー（stdio。Rust の sysml_v2_checker_mcp.exe など）の lint_sysml_file を、フォルダの
    各ファイルに呼ぶ。1 つのセッションで全部を呼ぶ。戻り値は {ファイルのパス: structuredContent}。"""
    import asyncio
    import shlex

    from fastmcp import Client
    from fastmcp.client.transports import StdioTransport

    argv = shlex.split(command, posix=False)
    out: dict[str, dict] = {}

    async def go() -> None:
        async with Client(StdioTransport(command=argv[0], args=argv[1:])) as client:
            for folder in folders:
                for path in sorted(folder.glob("*.sysml")):
                    r = await client.call_tool("lint_sysml_file", {"file_path": str(path), "directory": str(folder)},
                                               raise_on_error=False)
                    out[str(path)] = r.structured_content

    asyncio.run(go())
    return out


def checker(folder: Path, lint=lint_in_process) -> dict:
    """フォルダの各ファイルを MCP の lint（同じフォルダのファイルも読む）にかけた数。lint は
    (ファイル, フォルダ) → lint_sysml_file の結果。既定は同じプロセスの Python のチェッカー。"""
    files = {}
    total = {"errors": 0, "warnings": 0, "syntax_errors": 0, "hints": 0}
    for path in sorted(folder.glob("*.sysml")):
        r = lint(path, folder)
        s = r.get("summary") or {}
        hints = sum(1 for i in r.get("issues", []) if i.get("hint"))
        files[path.name] = {"errors": s.get("errors", 0), "warnings": s.get("warnings", 0),
                            "syntax_errors": s.get("syntax_errors", 0), "hints": hints,
                            "issues": [{k: i.get(k) for k in ("severity", "line", "rule", "message", "syntax_error")}
                                       for i in r.get("issues", []) if i.get("severity") in ("error", "warning")]}
        for key in total:
            total[key] += files[path.name][key]
    return {**total, "files": files}
