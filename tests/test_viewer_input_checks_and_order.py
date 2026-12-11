"""viewer の Graph IR の並びと、要求の検証のテスト（sysml_v2_viewer の V-M1・V-M2・V-L1）。

- V-M1: ビューごとに選んだノードの id を set のまま回していたので、Graph IR の `nodes`
  （と `/api/model` の `impact` のキー）の並びが、文字列のハッシュの種、つまりサーバーを
  起動するたびに変わっていた。今は意味モデルの `nodes` の順。
- V-M2: `pinned_positions` に `y` の無い値、`edit.find` に文字列でない値を渡すと 500 だった。
- V-L1: `pinned_positions` に `inf`・`nan` が座標として入っていた。JSON の `1e400`・`NaN` は、
  断るようにすると既定の 422 の処理が書き出せず 500 になるので、エラーの `input` では文字列にする。

（Rust 移植の一致確認で見つかった）
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from sysml_v2_checker_advanced.semantic_model import build_semantic_model
from viewer.backend.app import app
from viewer.graph_ir import build_graph_ir

_REPO = Path(__file__).resolve().parents[1]

# 満たす側の part が要求より前にある（要求のビューで、辺の相手が意味モデルの順で前に来る）
_TEXT = """package P {
    part def Wheel;
    part def Engine;
    part system {
        part w1 : Wheel;
        part w2 : Wheel;
        part w3 : Wheel;
        part w4 : Wheel;
        part engine : Engine;
    }
    requirement def Req1;
    requirement def Req2;
    satisfy requirement r1 : Req1 by system;
    satisfy requirement r2 : Req2 by system.engine;
    action def Drive {
        action start;
        action run;
        action stop;
        first start then run;
        then stop;
    }
    state def Mode {
        state off;
        state on;
        transition first off then on;
    }
}
"""

_VIEWS = ["structure", "requirement_traceability", "state_machine", "activity", "verification"]

client = TestClient(app)


@pytest.mark.parametrize("view_type", _VIEWS)
def test_graph_ir_nodes_follow_semantic_model_order(view_type):
    _, semantic_model = build_semantic_model(_TEXT)
    model_order = list(semantic_model["nodes"])
    finding_ids = set(model_order)  # verification ビューに起点を与える
    graph_ir = build_graph_ir(semantic_model, view_type=view_type, finding_element_ids=finding_ids)
    ids = [node["id"] for node in graph_ir["nodes"]]
    assert len(ids) >= 2
    assert ids == sorted(ids, key=model_order.index)


_SEED_SCRIPT = """
import json, sys
from fastapi.testclient import TestClient
from viewer.backend.app import app
client = TestClient(app)
out = {}
for view in sys.argv[2:]:
    data = client.post("/api/model", json={"text": open(sys.argv[1], encoding="utf-8").read(), "view_type": view}).json()
    out[view] = {"nodes": [n["id"] for n in data["graph_ir"]["nodes"]], "impact": list(data["impact"])}
print(json.dumps(out))
"""


def test_graph_ir_and_impact_order_do_not_depend_on_hash_seed(tmp_path):
    model = tmp_path / "model.sysml"
    model.write_text(_TEXT, encoding="utf-8")
    results = []
    for seed in ("1", "2", "3"):
        env = dict(os.environ, PYTHONHASHSEED=seed)
        proc = subprocess.run(
            [sys.executable, "-c", _SEED_SCRIPT, str(model), *_VIEWS],
            capture_output=True, text=True, encoding="utf-8", cwd=_REPO, env=env, timeout=300,
        )
        assert proc.returncode == 0, proc.stderr
        results.append(json.loads(proc.stdout))
    assert results[0] == results[1] == results[2]


def _post_model(body: str):
    return client.post("/api/model", content=body, headers={"content-type": "application/json"})


def test_pinned_position_without_y_is_422():
    response = client.post("/api/model", json={"text": _TEXT, "pinned_positions": {"$root::Wheel": {"x": 1}}})
    assert response.status_code == 422
    assert response.json()["detail"] == [{
        "type": "missing",
        "loc": ["body", "pinned_positions", "$root::Wheel", "y"],
        "msg": "Field required",
        "input": {"x": 1},
    }]


def test_non_finite_pinned_position_is_422():
    response = client.post("/api/model", json={"text": _TEXT, "pinned_positions": {"$root::Wheel": {"x": "inf", "y": 2}}})
    assert response.status_code == 422
    assert response.json()["detail"] == [{
        "type": "finite_number",
        "loc": ["body", "pinned_positions", "$root::Wheel", "x"],
        "msg": "Input should be a finite number",
        "input": "inf",
    }]


def test_non_finite_json_number_is_422_with_string_input():
    # 1e400 は Python の json で無限大になる。NaN は Python の json が受け付ける拡張
    response = _post_model('{"text": "package P;", "pinned_positions": {"a": {"x": 1e400, "y": NaN}}}')
    assert response.status_code == 422
    assert [(e["type"], e["input"]) for e in response.json()["detail"]] == [
        ("finite_number", "inf"),
        ("finite_number", "nan"),
    ]
    response = _post_model('{"text": NaN}')
    assert response.status_code == 422
    assert response.json()["detail"][0]["input"] == "nan"


def test_valid_pinned_position_still_moves_the_node():
    response = client.post("/api/model", json={"text": _TEXT, "pinned_positions": {"$root::Wheel": {"x": "40", "y": 30}}})
    assert response.status_code == 200
    node = next(n for n in response.json()["view_ir"]["nodes"] if n["id"] == "$root::Wheel")
    assert (node["x"], node["y"]) != (None, None)


@pytest.mark.parametrize("edit", [{"find": 1, "replace": "a"}, {"find": "P", "replace": {"a": 1}}, {"find": ["P"], "replace": "Q"}])
def test_non_string_edit_is_not_applied(edit):
    response = client.post(
        "/api/apply-fix",
        json={"text": "package P;", "source_range": {"start_offset": 0, "end_offset": 9}, "edit": edit},
    )
    assert response.status_code == 200
    assert response.json() == {"applied": False, "error": "候補の edit の find/replace が文字列ではありません"}
