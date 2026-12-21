"""構文エラーの行の案内（syntax_hints.py、MODELING_FEATURE_PLAN.md の F1）。

誤りの例は eval/pilot_parity の 2 つ目・4 つ目の held-out（LLM の初稿）で参照実装（Pilot 0.63.1）が構文エラーにした行。
案内の「正しい書き方」は Pilot で構文エラーにならないことを確かめた（2026-12-21）。
"""

import pytest

from sysml_v2_checker_advanced import mcp_server
from sysml_v2_checker_advanced.syntax_hints import hint_for_error, hint_for_line

# (誤りの行, 案内に含まれる語)
CASES = [
    ("package windturbine::behavior {", "パッケージ名に `::`"),
    ("calculation def RequiredHeatingPower {", "`calc def"),
    ("state machine def GreenhouseControlModeSM {", "`state def"),
    ("state machine vacuumSM : VacuumStateMachine;", "`state s : S;`"),
    ("event def ApproachDetected;", "`item def E;`"),
    ("enum definition CrossingStateKind {", "`enum def E"),
    ("literal stopped;", "`enum a;`"),
    ("let roomTemperature : ScalarValues::Real;", "`attribute x : Real;`"),
    ("reference user : User;", "`ref x : T;`"),
    ("input buildVolumeX = printer.buildVolumeX;", "`in attribute x : Real;`"),
    ("flow in inputGCode : GCode;", "`in item x : T;`"),
    ("expression heatingPower = a * b;", "`attribute e = a * 2.0;`"),
    ("initial state DayControl;", "`entry; then A;`"),
    ("entry state Stopped;", "`entry; then A;`"),
    ("initial transition to Standby;", "`entry; then A;`"),
    ("transition openToAlarming {", "1 文で書く"),
    ("from open;", "`transition t first A accept e if cond then B;`"),
    ("to alarming;", "`transition t first A accept e if cond then B;`"),
    ("when trainDetected;", "`transition t first A accept e if cond then B;`"),
    ("guard isSunset == true;", "`transition t first A accept e if cond then B;`"),
    ("transition idle to heating;", "`transition t first A accept e if cond then B;`"),
    ("transition t1 from stopped to starting when windSpeed > 0[m/s]", "`transition t first A accept e if cond then B;`"),
    ("transition Stopped -> Starting", "`transition t first A accept e if cond then B;`"),
    ("succession createMap then planRoute then cleanWhileMoving;", "つなぐのは 2 つだけ"),
    ("succession returnToDock then finalState;", "`succession first a then b;`"),
    ("connection lidarSensor.scanDataOut to controlBoard.lidarDataIn via sensorLink;", "`connection c : L connect a.p to b.q;`"),
    ("end lidarIn : in;", "方向は書けない"),
    ("end MeasureEnvironment.measuredTemperature;", "`end a : P;`"),
    ("end closeCrossingAction::gateLowered;", "`end a : P;`"),
    ("perform grind by grinder;", "`allocate s.g to s.m;`"),
    ("verify reqBusVoltage by busVoltageTest;", "objective"),
    ("verify requirement HeatingTimeLimit by printer;", "objective"),
    ("binding connector measureTempBinding {", "`bind a = b;`"),
    ("attribute crossingSystem::barrierGate::gateLength = 6.0[m];", "再定義する"),
    ("attribute turbine.pitchDrive.maximumPitchRate = 10.0; // degree/s", "再定義する"),
    ("action producePart::parseGCode {", "`action :>> parseGCode"),
    ("satisfy vacuum satisfies reqSuction;", "`satisfy r by x;`"),
    ("expose createMap.robot = robot;", "`bind a.b = c;`"),
    ('doc = "定格出力の±5%に保つこと";', "`doc /* 説明 */`"),
    ("assigned airDensity = 1.225[kg/m^3];", "`attribute :>> speed = 12.0;`"),
    ("assert pitchRate <= 10[deg/s];", "`require constraint"),
    ("exhibit operatingMode : TurbineOperatingStateMachine;", "`exhibit state x : S;`"),
    ("first action measureEnvironment : MeasureEnvironment;", "`first start; then action a : A;`"),
    ("part frame : Frame;", "`frame` は予約語"),
    ("out item message : DisplayMessage;", "`message` は予約語"),
    ("inout item flow : PowerFlow;", "`flow` は予約語"),
    ("action decide : DecideChargeDischarge;", "`decide` は予約語"),
    ("then action decide;", "`decide` は予約語"),
    ("then decide;", "`decide` は予約語"),
    ("perform managePower.decide;", "`decide` は予約語"),
    ("flow decide.targetFloor to travel.targetFloor;", "`decide` は予約語"),
]


@pytest.mark.parametrize("line, expected", CASES)
def test_hint_for_common_mistakes(line, expected):
    hint = hint_for_line(line)
    assert hint is not None and expected in hint, hint


# 案内が勧める正しい書き方（Pilot で構文エラーにならない）には、案内が当たらない
CORRECT = [
    "package Inner {",
    "calc def RequiredPower {",
    "state def ControlModes {",
    "item def ApproachDetected;",
    "occurrence def ApproachEvent;",
    "enum def Mode {",
    "enum stopped;",
    "attribute roomTemperature : Real;",
    "ref user : User;",
    "ref part owner : User;",
    "in attribute gain : Real;",
    "out attribute level : Real = 1.0;",
    "in item raw : Packet;",
    "attribute e = a * 2.0;",
    "entry; then A;",
    "transition t first A accept Ready if temp > 1.0 then B;",
    "succession s1 first a then b;",
    "first a then b;",
    "connection conn connect sensor.out1 to board.in1;",
    "interface link : Link connect sensor.out1 to board.in1;",
    "end a : DataPort;",
    "perform action grind : Grind;",
    "perform s2.g;",
    "allocate s.g to s.m;",
    "objective { verify r; }",
    "bind act.y = x;",
    "part :>> grinder {",
    "attribute :>> rate = 900.0;",
    "satisfy r by p;",
    "doc /* 説明 */",
    "require constraint { pitchRate <= 10.0 }",
    "assert constraint { pitchRate <= 10.0 }",
    "exhibit state mode : Modes;",
    "first start;",
    "then action measure : M;",
    "out item 'frame' : Inner::Packet;",
    "private import ScalarValues::*;",
]


@pytest.mark.parametrize("line", CORRECT)
def test_no_hint_for_correct_forms(line):
    assert hint_for_line(line) is None


def test_hint_ignores_comments():
    assert hint_for_line("// calculation def is not SysML v2") is None
    assert hint_for_line("attribute x : Real; /* let y */") is None


def test_hint_looks_at_previous_line_for_continued_statement():
    lines = ["state def S {", "    transition daytimeControl", "        to nightControl", "}"]
    # ANTLR は文の続きの行でエラーを出す
    assert "1 文で書く" in hint_for_error(lines, 3)
    # 前の行が文の終わり（; { }）なら見ない
    assert hint_for_error(["let x : Real;", "}"], 2) is None
    assert hint_for_error(lines, None) is None
    assert hint_for_error(lines, 99) is None


def test_mcp_lint_attaches_hint_to_syntax_errors():
    text = "package P {\n    calculation def C {\n    }\n}\n"
    result = mcp_server.lint_sysml_text(text)
    syntax = [i for i in result["issues"] if i.get("rule") == "parse"]
    assert syntax and syntax[0]["line"] == 2
    assert "`calc def" in syntax[0]["hint"]
    assert "hint の付いた構文エラー" in result["note"]


def test_mcp_lint_no_hint_when_unknown():
    text = "package P {\n    part def A {\n}\n"
    result = mcp_server.lint_sysml_text(text)
    syntax = [i for i in result["issues"] if i.get("rule") == "parse"]
    assert syntax
    assert all("hint" not in i for i in syntax)
