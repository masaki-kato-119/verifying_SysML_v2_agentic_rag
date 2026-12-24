"""viewer の図の表記を、記録してある Pilot の図（pilot/*.puml）と比べる。

    python eval/viewer_notation/compare.py [見本の名前 ...]

比べるのは、箱（キーワード・名前・斜体かどうか）、区画の行、関連（種類・向き・ラベル）、親子。
場所・大きさ・色は比べない。わざと合わせていないもの（理由は README.md）は、比べる前に両方から外すか、そろえる。
違いが残れば 1 で終わる。
"""

from __future__ import annotations

import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional, Tuple

HERE = Path(__file__).resolve().parent
SAMPLES = HERE / "samples"
sys.path.insert(0, str(HERE.parents[1]))

START, END = "[start]", "[end]"
# 親子を表す線（viewer は入れ子で描く）
_OWNERSHIP = {"o--", "*--", "+---", "--"}
_ARROWS = {"--|>": "specialization", "--:|>": "typing", "--||>": "redefinition"}
_WRAPPERS = {"thenClause", "elseClause", "body"}  # Pilot だけが描く、if・loop の中の枠
_BOX = re.compile(r'^(?:comp|rec) (?:def|usage) "(.*)" as (E\d+) *(.*?) *\{$')
_PSEUDO = re.compile(r'^(portin|portout|port|fork|join|choice|send|accept) "(.*)" as (E\d+)(?: +(<<.*>>))? *$')
_LINK = re.compile(r'^(E\d+|\[\*\]) +(\S+) *(?:"([^"]*)")?(E\d+|\[\*\]) *(?:: ?(.*))?$')

Facts = Counter


def _plain(text: str) -> str:
    text = re.sub(r"<U\+([0-9A-F]{4})>", lambda m: chr(int(m.group(1), 16)), text)
    text = text.replace('""', "")  # メタデータの等幅の印
    text = re.sub(r"</?(?:b|i|s|size[^>]*)>|<&\w+>|\*\*|//|^~(?=<)", "", text)
    return re.sub(r"\s+", " ", text).strip()


def _keywords(text: str) -> Tuple[str, ...]:
    return tuple(re.sub(r"\s+", " ", re.sub(r"\(T,blue\)", "", k)).strip() for k in re.findall(r"<<(.*?)>>", text))


class Diagram:
    """両方の図を同じ形にしたもの。"""

    def __init__(self) -> None:
        self.boxes: Dict[str, Dict] = {}
        self.links: List[Tuple[str, str, str, str]] = []

    def box(self, box_id: str, parent: Optional[str], keywords: Tuple[str, ...], title: str, italic: bool = False) -> None:
        self.boxes[box_id] = {"parent": parent, "keywords": keywords, "title": title, "italic": italic, "rows": []}

    def _label(self, box_id: str) -> str:
        return self.boxes[box_id]["title"] if box_id in self.boxes else box_id

    def facts(self) -> Facts:
        out: Facts = Counter()
        for box in self.boxes.values():
            words = " ".join(f"«{k}»" for k in box["keywords"])
            out[f"箱 {words} {box['title']}{' (斜体)' if box['italic'] else ''}"] += 1
            if box["parent"] is not None:
                out[f"親子 {self._label(box['parent'])} > {box['title']}"] += 1
            for title, row in box["rows"]:
                out[f"行 {box['title']} / {title} / {row}"] += 1
        for kind, a, b, label in self.links:
            ends = [self._label(a), self._label(b)]
            if kind in ("connection", "binding"):  # 向きの無い線
                ends.sort()
            out[f"線 {ends[0]} -{kind}-> {ends[1]}{' : ' + label if label else ''}"] += 1
        return out


# ---------------------------------------------------------------- Pilot


def read_pilot(puml: str) -> Diagram:
    d = Diagram()
    stack: List[Optional[str]] = []
    moved: Dict[str, str] = {}  # 描かない箱 → 代わりの箱
    compartment = ""
    in_note = False
    links = []
    frame_of_link: List[Optional[str]] = []

    def owner() -> Optional[str]:
        return next((s for s in reversed(stack) if s is not None), None)

    def title_of(raw: str) -> str:
        return re.sub(r" ?:> ?", " :>", _plain(raw))

    for line in puml.splitlines():
        if line.startswith("note as"):
            in_note = True
        if in_note:
            in_note = not line.startswith("end note")
            continue
        package = re.match(r'^package "(.*)" as (E\d+) +\{$', line)
        box, pseudo, link = _BOX.match(line), _PSEUDO.match(line), _LINK.match(line)
        if package:
            if stack:  # 一番外は、ファイルを表す枠
                d.box(package[2], owner(), (), package[1])
            stack.append(package[2] if stack else None)
        elif box:
            raw, box_id, keywords = box[1], box[2], _keywords(box[3])
            title = title_of(raw.split("\\n")[0])
            compartment = ""
            if title in _WRAPPERS:
                moved[box_id] = owner()
                stack.append(None)
                continue
            if title == "«objective»":
                title, keywords = "obj", ("requirement",)
            parent = owner()
            d.box(box_id, parent, keywords, title, "<i>" in raw)
            for extra in raw.split("\\n")[1:]:
                d.boxes[box_id]["rows"].append(("", _plain(extra)))
            stack.append(box_id)
        elif pseudo:
            kind, raw, box_id = pseudo[1], pseudo[2], pseudo[3]
            first, *rest = raw.split("\\n")
            keyword = {"portin": "in", "portout": "out", "port": "in"}.get(kind, kind)
            d.box(box_id, owner(), _keywords(pseudo[4]) if pseudo[4] else (keyword,), _plain(first))
            d.boxes[box_id]["rows"] += [("", _plain(r)) for r in rest]
        elif line.startswith("desc "):
            m = re.match(r'^desc ".*" as (E\d+) *: *(.*)$', line)
            d.boxes[m[1]]["rows"].append(("", _plain(m[2])))
        elif link:
            links.append(link)
            frame_of_link.append(owner())
        elif line.strip() == "}":
            stack.pop()
        elif line.startswith("##"):
            compartment = re.sub(r"##|//", "", line)
        elif stack and owner() and line.strip() and line.strip() != "--":
            rows = d.boxes[owner()]["rows"]
            if compartment == "metadata" and line.startswith('""  '):  # メタデータの中身は、viewer では 1 つの行
                rows[-1] = (compartment, f"{rows[-1][1]} {_plain(line)}")
            else:
                rows.append((compartment, _plain(line.replace("\\n", " "))))

    # alias が指す定義は、Pilot だけがもう一度描く
    first_of: Dict[Tuple, str] = {}
    inside = {link[4] for link in links if link[2] in _OWNERSHIP}
    for box_id, b in list(d.boxes.items()):
        if not b["keywords"] or not b["keywords"][-1].endswith(" def"):
            continue
        same = first_of.setdefault((b["parent"], b["title"]), box_id)
        if same == box_id:
            continue
        moved[box_id] = same
        for link in links:
            if link[1] == box_id and link[2] in _OWNERSHIP and not any(
                    k[1] == same and k[4] == link[4] for k in links if k[2] in _OWNERSHIP):
                moved.setdefault(link[4], "")
        # 描き直した定義の中身も描き直されるが、親子の線は最初のものにつながることがある
        for other, b2 in d.boxes.items():
            if other not in inside and b2["parent"] == b["parent"] and any(
                    i in inside and o["title"] == b2["title"] for i, o in d.boxes.items()):
                moved.setdefault(other, "")
    # 継承した要素（^）は、viewer は描かない。線は、持ち主につなぐ
    for link in links:
        if link[2] in _OWNERSHIP and link[4] in d.boxes and d.boxes[link[4]]["title"].startswith("^"):
            moved[link[4]] = link[1]

    def end(box_id: str) -> str:
        while box_id in moved:
            box_id = moved[box_id]
        return box_id

    for link, frame in zip(links, frame_of_link):
        a, arrow, count, b, label = link[1], link[2], link[3], link[4], _plain(link[5] or "")
        if arrow in _OWNERSHIP:
            if a not in moved and b not in moved and b in d.boxes:
                d.boxes[b]["parent"] = a
                if count:
                    d.boxes[b]["title"] = _with_count(d.boxes[b]["title"], count)
            continue
        if a in moved and not end(a) or b in moved and not end(b) or a in moved and arrow in _ARROWS:
            continue
        if "via>>" in label:  # 送受信のポートは、viewer は文字で示す
            continue
        a = START if a == "[*]" else end(a)
        b = END if b == "[*]" else end(b)
        thick = re.match(r"-\[thickness=(\d),?(dotted)?\]-(>?)", arrow)
        if arrow in _ARROWS:
            kind = _ARROWS[arrow]
        elif thick:
            kind = "allocation" if thick[2] else {"3": "connection", "5": "binding"}[thick[1]]
        elif label.startswith("<<"):
            kind, label = label.strip("<>"), ""
        elif arrow == "-->":
            kind = "arrow"
        elif arrow == "..":  # コメントから対象へ
            continue
        else:
            raise ValueError(f"知らない線: {link[0]}")
        if a in (START,) or b in (END,):
            a, b = (frame if x in (START, END) else x for x in (a, b))
            kind = "start" if link[1] == "[*]" else "end"
        d.links.append((kind, a, b, re.sub(r"^: *", "", label) if kind == "arrow" else ""))
    for box_id in moved:
        d.boxes.pop(box_id, None)
    for b in d.boxes.values():
        b["rows"] = [(t, re.sub(r"::> ?\S+$", "", r)) for t, r in b["rows"] if not r.startswith("^")]
    return d


# viewer にだけある・違う描き方をするもの（理由は README.md）
_DELIBERATE = [
    # objective は、線ではなく入れ子で描く
    (r"- 線 .* -objective-> .*", "objective"), (r"[-+] 親子 .* > (?:obj|o)$", "objective"),
    # 引数は、Pilot が省くところでも描く（制約の定義・計算の使用・解析の戻り値）
    (r"\+ 行 .* / parameters / .*", "引数"), (r"\+ 箱 «(?:in|out)» .*", "引数"),
    (r"\+ 親子 (?:An > r|calc1 > [xy])$", "引数"),
    (r"- (?:箱 «in» seq|親子 noname > seq)$", "for の範囲"), (r"\+ 行 noname /  / .* in .*", "for の範囲"),
    (r"\+ 行 .* / bindings / .*", "属性どうしの bind"),
    # 代入は、Pilot は箱を描かず、前後の線も切れる
    (r"\+ 箱 «assignment action» .*", "代入"), (r"\+ 行 \w+ /  / .* := .*", "代入"), (r"\+ 親子 Flowy > x$", "代入"),
    (r"\+ 線 (?:r1 -arrow-> x|x -end-> Flowy)$", "代入"),
    (r"\+ 線 a1 -arrow-> a2 : Msg$", "message"),
    (r"\+ 線 (?:one|two): Wheel -typing-> Wheel$", "variant の型"),
    (r"- 行 A / attributes / q: Real$|\+ 箱 «attribute» q: Real$|\+ 親子 A > q: Real$|\+ 行 q: Real / .*", "中身のある属性"),
    (r"\+ 箱 «perform» drive$", "一部だけを描くビューでの perform"),
]


def _with_count(title: str, count: str) -> str:
    m = re.match(r"^(.*?)( :>.*)?$", title)
    return f"{m[1]}[{count}]{m[2] or ''}"


# ---------------------------------------------------------------- viewer

_SVG = "{http://www.w3.org/2000/svg}"
_MARKER_KINDS = {"sysml-specialization": "specialization", "sysml-typing": "typing",
                 "sysml-redefinition": "redefinition", "sysml-arrow": "arrow", "sysml-open": "depend"}


def read_viewer(svg: str) -> Diagram:
    d = Diagram()
    root = ET.fromstring(svg)
    rects: Dict[str, Tuple[float, float, float, float]] = {}
    rows = []

    def texts(g, css: str) -> List[str]:
        return ["".join(t.itertext()) for t in g.iter() if t.get("class") == css]

    for g in root.iter(f"{_SVG}g"):
        css = (g.get("class") or "").split()
        if "sysml-node" not in css or "sysml-edge-node" in css:
            continue
        box_id, rect = g.get("data-element-id"), g.find(f"{_SVG}rect")
        rects[box_id] = tuple(float(rect.get(k)) for k in ("x", "y", "width", "height"))
        if "sysml-row" in css:
            text = next(t for t in g if t.get("class") == "sysml-row-text")
            rows.append((box_id, re.sub(r"\s+", " ", " ".join(text.itertext()))))
            continue
        title = texts(g, "sysml-title")[0]
        kind = g.get("data-type")
        if "sysml-port-node" in css:
            tip = g.find(f"{_SVG}title").text
            keywords = (re.match(r"«(.*?)»", tip)[1],)
            if kind in ("param", "calc_parameter"):
                keywords = ("引数",)  # 左右は、親が決まってから見る
        elif "sysml-control-node" in css:
            keywords = ({"decide_node": "choice", "merge_node": "choice"}.get(kind, kind.split("_")[0]),)
        else:
            keywords = tuple(k.strip("«»") for k in texts(g, "sysml-keyword"))
        italic = any(t.get("class") == "sysml-title" and t.get("font-style") == "italic" for t in g.iter())
        d.box(box_id, None, tuple("requirement" if k == "objective" else k for k in keywords), title, italic)
        # 区画の見出しと行は、上から順に並んでいる
        compartment = ""
        for t in g:
            if t.tag == f"{_SVG}line":
                compartment = ""
            elif t.get("class") == "sysml-compartment":
                compartment = t.text
            elif t.get("class") == "sysml-note":
                d.boxes[box_id]["rows"].append((compartment, re.sub(r" via \S+$", "", " ".join(t.itertext()))))
        d.boxes[box_id]["blocks"] = [(float(t.get("y")), t.text) for t in g if t.get("class") == "sysml-compartment"]

    def container(box_id: str) -> Optional[str]:
        x, y, w, h = rects[box_id]
        cx, cy = x + w / 2, y + h / 2
        around = [(r[2] * r[3], i) for i, r in rects.items() if i != box_id and i in d.boxes
                  and r[0] <= cx <= r[0] + r[2] and r[1] <= cy <= r[1] + r[3] and r[2] * r[3] > w * h]
        return min(around)[1] if around else None

    for box_id, b in d.boxes.items():
        b["parent"] = container(box_id)
        if b["keywords"] == ("引数",):
            x, _, w, _ = rects[box_id]
            px, _, pw, _ = rects[b["parent"]]
            b["keywords"] = ("out" if x + w / 2 > px + pw / 2 else "in",)
    for row_id, text in rows:
        owner = container(row_id)
        y = rects[row_id][1]
        title = max(b for b in d.boxes[owner]["blocks"] if b[0] <= y + 1)[1]
        # 多重度は、Pilot は行に出さない
        d.boxes[owner]["rows"].append((title, re.sub(r"\[[\w.*]+\](?= |$)", "", text, count=1)))

    labels = {t.get("data-edge-id"): t.text for t in root.iter(f"{_SVG}text") if t.get("class") == "sysml-edge-label"}
    for line in root.iter(f"{_SVG}line"):
        if line.get("class") != "sysml-edge":
            continue
        marker = re.sub(r"url\(#(.*)\)", r"\1", line.get("marker-end") or "")
        label = labels.get(line.get("data-edge-id")) or ""
        width = line.get("stroke-width")
        if width == "3":
            kind = "connection"
        elif width == "5":
            kind = "allocation" if marker else "binding"
        elif label.startswith("«"):
            kind, label = label.strip("«»"), ""
        else:
            kind = _MARKER_KINDS[marker]
        if line.get("data-start"):
            kind, label = "start", ""
        elif line.get("data-end"):
            kind, label = "end", ""
        d.links.append((kind, line.get("data-from"), line.get("data-to"), label if kind == "arrow" else ""))
    return d


def render(text: str, view_type: str) -> str:
    from sysml_v2_checker_advanced.semantic_model import build_semantic_model
    from viewer.graph_ir import build_graph_ir
    from viewer.svg_renderer import render_svg
    from viewer.view_ir import build_view_ir

    _, model = build_semantic_model(text)
    return render_svg(build_view_ir(build_graph_ir(model, view_type, text=text)))


def compare(name: str) -> List[str]:
    """違いの一覧。`+` は viewer にだけ、`-` は Pilot にだけあるもの。"""
    text = (SAMPLES / f"{name}.sysml").read_text(encoding="utf-8")
    pilot = read_pilot((HERE / "pilot" / f"{name}.puml").read_text(encoding="utf-8")).facts()
    ours = read_viewer(render(text, "structure")).facts()
    out = [f"- {k}" for k in sorted((pilot - ours).elements())] + [f"+ {k}" for k in sorted((ours - pilot).elements())]
    for view in ("state_machine", "activity"):  # 一部だけを描くビューは、余計なものが無いことだけ確かめる
        part = read_viewer(render(text, view)).facts()
        out += [f"+ [{view}] {k}" for k in sorted((part - pilot).elements())]
    return [line for line in out if not any(re.match(p, line.replace("[activity] ", "")) for p, _ in _DELIBERATE)]


def main() -> int:
    names = sys.argv[1:] or sorted(p.stem for p in SAMPLES.glob("*.sysml"))
    failed = 0
    for name in names:
        differences = compare(name)
        failed += bool(differences)
        print(f"{name}: {'同じ' if not differences else f'違い {len(differences)} 件'}")
        for line in differences:
            print("  " + line)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
