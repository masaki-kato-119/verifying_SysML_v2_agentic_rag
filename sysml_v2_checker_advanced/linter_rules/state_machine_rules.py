"""state_machine_rulesのMixin。

sysml_v2_checker_advanced.linter.SysMLAdvancedLinter に多重継承で合成される。
単独では使わない(self.issues/self.symbols等、本体側__init__の状態に依存する)。
"""

from typing import Dict

from ..constants import (
    SEVERITY_ERROR,
    SEVERITY_WARNING,
)
from ..lint_issue import LintIssue

# parallel な state は遷移を持てない(8.2.2.11)。所有者として見る型。
# state_def / state_usage の両方で参照実装がエラーを返すことを実測済み
# （2026-09-04）。数えるのは AST の `transition` ノードだけ:
# `then b;`・`transition first a then b;` はどちらも transition になり、
# `succession a then b;` は state 本体では参照実装がそもそも別のエラーを
# 返す（＝この制約の対象として観測できない）ため含めない。
_PARALLEL_STATE_NODE_TYPES = ("state_def", "state_usage")

# `transition ... then done;`の`done`と`first start`の`start`は、ローカルに
# 宣言せずに使える標準ライブラリ側の暗黙の状態。参照実装は宣言が無くても
# クリーンと判定する（2026-09-07に実測。canaryを前後に挟んで実施）。
# 実測できた2つだけを挙げる（他にも暗黙名があるかもしれないが、推測で
# 増やすと逆に検出漏れになるので、見つかった時点で足す）。
_IMPLICIT_STATE_NAMES = frozenset({"start", "done"})

class StateMachineRulesMixin:
    def _check_state_def(self, node: Dict, namespace: str) -> None:
        """
        ステート定義のチェック
        
        型参照と遷移を検証します。
        
        Args:
            node: state_defノード
            namespace: 現在の名前空間
        """
        name = node.get("name")
        
        # 継承チェック（型参照）
        if "inheritance" in node and node["inheritance"]:
            base = node["inheritance"].get("base")
            if base and not self._find_type_in_symbols(base):
                self.issues.append(LintIssue(
                    SEVERITY_ERROR,
                    f"State '{name}' が存在しない型 '{base}' を参照しています",
                    node
                ))
    def _find_state_in_symbols(self, state_name: str) -> bool:
        """
        シンボルテーブルでtransitionの参照先（ステート等）を検索

        `self.symbols`（型解決用）だけでなく`self.element_refs`（要素参照用）
        も走査する。`action_usage`のようなoccurrence系の参照先は
        `self.element_refs`に登録されるため、両方を見ないと誤って
        「存在しません」と検出してしまう。

        Args:
            state_name: 検索する参照先の名前

        Returns:
            参照先が見つかった場合True
        """
        for registry in (self.symbols, self.element_refs):
            for sym_name, sym_node in registry.items():
                if (sym_node.get("type") in self.TRANSITION_ENDPOINT_NODE_TYPES and
                    (sym_name.endswith(f"::{state_name}") or
                     sym_name == state_name or
                     sym_name.split("::")[-1] == state_name)):
                    return True
        return False
    def _transition_endpoint_is_missing(self, name: str) -> bool:
        """transitionのsource/targetが「存在しない」と**断定できる**場合だけTrue。

        2026-09-07の実測（730件コーパスのルール別一致率）で`_check_transition`の
        confidenceは0.250（単独発火4ファイル中3件が参照実装と不一致）だった。
        失敗形は2種あり、原因も別だった:

        1. **修飾名**（`S2::S3`・`s1::s2`。ソースの`S2.S3`をパーサーが`::`へ
           正規化したもの）。シンボル表は入れ子を保持せずpackage直下に平坦登録
           する（`StateTest::S3`）ため、`::S2::S3`で終わる登録名は存在せず、
           末尾セグメントのフォールバックも多セグメント文字列と比較になるので
           必ず外れる。connectのエンド参照と同じ構造的な原因
           （`_end_reference_is_missing`のdocstring参照）。
        2. **`done`**（`accept Exit then done;`・`then done;`）。ローカル宣言では
           なく標準ライブラリ側の暗黙の状態なので、どの登録にも現れない。

        参照実装(jar 0.61.0)へ問い合わせて確定した境界（2026-09-07、canaryを
        前後に挟んで実施）:

        - `transition first a then done;` → クリーン。`first start` も同じ。
        - `transition first a then noSuchState;` → エラー
          `Couldn't resolve reference to Feature 'noSuchState'.`
        - `then b.c`（入れ子だが解決できる） → クリーン
        - `then b.noSuch` → エラー
        - `first a.a2`（ソース側の入れ子） → クリーン

        つまり制約自体は実在し、未宣言の単純名を落とすのは正しい。修飾名の解決
        には入れ子・型の解決が要るので**その形は判定対象外**にする（検出漏れは
        許容し、偽陽性は出さない）。
        """
        if not name:
            return False
        if name in _IMPLICIT_STATE_NAMES:
            return False
        # 修飾名は入れ子/型の解決が必要なので判定しない。
        if "::" in name:
            return False
        # importで持ち込まれた名前・中身の見えない名前空間由来の可能性がある
        # 参照も判定しない（単一ファイルlintでは不在を証明できない）。
        if self._is_unverifiable_reference(name):
            return False
        return not self._find_state_in_symbols(name)

    def _check_transition(self, node: Dict, namespace: str) -> None:
        """
        遷移のチェック
        
        ソース/ターゲットステートの存在を検証します。
        
        Args:
            node: transitionノード
            namespace: 現在の名前空間
        """
        source = node.get("source")
        target = node.get("target")
        
        if self._transition_endpoint_is_missing(source):
            self.issues.append(LintIssue(
                SEVERITY_ERROR,
                f"Transition のソースステート '{source}' が存在しません",
                node
            ))
        
        if self._transition_endpoint_is_missing(target):
            self.issues.append(LintIssue(
                SEVERITY_ERROR,
                f"Transition のターゲットステート '{target}' が存在しません",
                node
            ))

        self._check_transition_trigger_type(node)

    def _check_transition_trigger_type(self, node: Dict) -> None:
        """accept のトリガーの型が定義として解決できるかを確かめる（2026-09-24）。

        `accept TimerEvent` / `accept t : Tick` の TimerEvent・Tick は型で、
        参照実装は未定義なら `Couldn't resolve reference to Type 'TimerEvent'.` を
        返す。`event TimerEvent;` のような event の usage を指しても型ではないので
        同じくエラー（`A usage must be typed by definitions.`）。item def・
        attribute def・part def・ライブラリの型（import 済みの Boolean 等）は可。
        `accept after ...` / `accept when ...`（時間・変化のトリガー）は、
        `accept t : Tick when ...` のように型を書いたときだけ見る（型の無い
        `accept t when ...` の t は受け取るものの名前）。判定は他の型参照と同じ _find_type_in_symbols で、
        検証不能な参照は通す。
        """
        trigger = node.get("trigger")
        if not isinstance(trigger, dict) or (trigger.get("trigger_kind") and not trigger.get("type_name")):
            return
        spec = trigger.get("payload_spec") or {}
        # `accept t : Tick` なら型は Tick、`accept Tick` なら参照そのものが型。`accept t :> f`・`accept t = v` の t は名前
        named = any(spec.get(key) for key in ("redefines", "value", "shortName"))
        type_name = trigger.get("type_name") or (None if named else trigger.get("reference"))
        if not isinstance(type_name, str) or not type_name:
            return
        if self._find_type_in_symbols(type_name):
            # self.symbols には usage（event occurrence 等）も入っているので、
            # 解決先が usage だけなら型ではない（`event occurrence tick : O;` の
            # あとの `accept tick`。参照実装は `A usage must be typed by definitions.`）
            matches = [
                sym for key, sym in self.symbols.items()
                if key == type_name or key.endswith(f"::{type_name}")
            ]
            if (
                matches
                and type_name not in self.types
                and all((m.get("type") or "") in _TRIGGER_USAGE_TYPES for m in matches)
            ):
                self.issues.append(LintIssue(
                    SEVERITY_ERROR,
                    f"A usage must be typed by definitions. accept のトリガー '{type_name}' は usage で、"
                    "型ではない（item def などの定義を書き、それを accept する）",
                    node
                ))
            return
        self.issues.append(LintIssue(
            SEVERITY_ERROR,
            f"Couldn't resolve reference to Type '{type_name}'. accept のトリガーは型（item def・"
            "attribute def など）で書く。`event X;` は型を宣言しない"
            f"（例: `item def {type_name};` を定義して `accept {type_name}` とする）",
            node
        ))
    def _check_parallel_state_has_no_transitions(self, node: Dict, namespace: str) -> None:
        """parallel な state は succession/transition を持てない (8.2.2.11)。

        参照実装との比較評価で見つかった偽陰性（TransitionUsage_invalid.sysml、
        比較レポートv2 §v2-3、`A parallel state cannot have successions or
        transitions.`）。`state def S parallel { ... then b; ... }` と
        `state s parallel { ... }` の両方が対象（参照実装で実測）。
        """
        if not node.get("isParallel"):
            return
        name = node.get("name", namespace)
        for child in node.get("children", []):
            # `then state b;`・`first a then b;`（succession）も（2026-12-27）
            if isinstance(child, dict) and (child.get("type") in ("transition", "succession", "succession_usage")
                                            or child.get("isThen")):
                self.issues.append(LintIssue(
                    SEVERITY_ERROR,
                    f"[8.2.2.11] parallel state '{name}' は遷移を持てません",
                    child
                ))

    def _check_state_machine_consistency(self) -> None:
        """
        ステートマシン関連の整合性チェック
        
        初期状態が1つだけか、遷移の整合性などをチェックします。
        """
        # 初期状態の一意性チェック
        if len(self.initial_nodes) > 1:
            self.issues.append(LintIssue(
                SEVERITY_ERROR,
                f"初期状態が{len(self.initial_nodes)}個定義されています。初期状態は1つだけである必要があります。",
                self.initial_nodes[1] if len(self.initial_nodes) > 1 else None
            ))
    def _check_state_advanced_rules(self) -> None:
        """
        ステート高度ルールチェック (SysML v2 8.2.2.18)
        
        - StateDefBody の isParallel フラグチェック
        - Entry/Do/Exit Actions の kind 検証
        - Transition の複雑な構造チェック
        """
        for sym_name, sym_node in self.symbols.items():
            if sym_node.get("type") == "state_def":
                self._check_state_def_body_structure(sym_node, sym_name)
                self._check_state_actions(sym_node, sym_name)
            if sym_node.get("type") in ("state_def", "state_usage"):
                self._check_state_action_duplicates(sym_node, sym_name)

        # 遷移の詳細チェック
        for transition in self.transitions:
            self._check_transition_advanced_structure(transition)
    def _check_state_def_body_structure(self, state_node: Dict, state_name: str) -> None:
        """
        StateDefBody の構造チェック (8.2.2.18)
        
        Args:
            state_node: ステートノード
            state_name: ステート名
        """
        is_parallel = state_node.get("isParallel", False)
        children = state_node.get("children", [])
        
        # isParallel フラグの整合性チェック
        if is_parallel:
            # パラレルステートは複数の子ステートを持つべき
            child_states = [child for child in children if isinstance(child, dict) and child.get("type") == "state_def"]
            if len(child_states) < 2:
                self.issues.append(LintIssue(
                    SEVERITY_WARNING,
                    f"[8.2.2.18] パラレルステート '{state_name}' に子ステートが {len(child_states)} 個しかありません（2個以上推奨）",
                    state_node
                ))
        
        # EntryTransitionMember の構造チェック
        entry_transitions = [child for child in children if isinstance(child, dict) and child.get("type") == "entry_transition"]
        if len(entry_transitions) > 1:
            self.issues.append(LintIssue(
                SEVERITY_ERROR,
                f"[8.2.2.18] ステート '{state_name}' に複数のエントリ遷移が定義されています",
                state_node
            ))
    def _check_state_actions(self, state_node: Dict, state_name: str) -> None:
        """
        Entry/Do/Exit Actions の kind 検証 (8.2.2.18)
        
        Args:
            state_node: ステートノード
            state_name: ステート名
        """
        children = state_node.get("children", [])
        
        for child in children:
            if isinstance(child, dict):
                child_type = child.get("type")
                kind = child.get("kind")
                
                # EntryActionMember の kind チェック
                if child_type == "entry_action":
                    if kind != "entry":
                        self.issues.append(LintIssue(
                            SEVERITY_ERROR,
                            f"[8.2.2.18] EntryAction で kind = '{kind}' が設定されていますが、'entry' である必要があります",
                            child
                        ))
                
                # DoActionMember の kind チェック
                elif child_type == "do_action":
                    if kind != "do":
                        self.issues.append(LintIssue(
                            SEVERITY_ERROR,
                            f"[8.2.2.18] DoAction で kind = '{kind}' が設定されていますが、'do' である必要があります",
                            child
                        ))
                
                # ExitActionMember の kind チェック
                elif child_type == "exit_action":
                    if kind != "exit":
                        self.issues.append(LintIssue(
                            SEVERITY_ERROR,
                            f"[8.2.2.18] ExitAction で kind = '{kind}' が設定されていますが、'exit' である必要があります",
                            child
                        ))
    def _check_state_action_duplicates(self, state_node: Dict, state_name: str) -> None:
        """
        Entry/Do/Exit Actions はそれぞれ最大1つまで (8.2.2.18)

        参照実装（OMG SysML v2 Pilot Implementation）との比較評価
        （2026-08-28、eval/SYSML_LINTER_REFERENCE_COMPARISON_REPORT.md §4.1）で
        発見した偽陰性。state_def/state_usageの両方に適用する
        （StateSubactions_invalid.sysmlが両方でテストしているため）。

        Args:
            state_node: ステートノード（state_defまたはstate_usage）
            state_name: ステート名
        """
        labels = {"entry_action": "entry", "do_action": "do", "exit_action": "exit"}
        counts: Dict[str, int] = {}
        for child in state_node.get("children", []):
            if not isinstance(child, dict):
                continue
            child_type = child.get("type")
            if child_type not in labels:
                continue
            counts[child_type] = counts.get(child_type, 0) + 1
            if counts[child_type] > 1:
                self.issues.append(LintIssue(
                    SEVERITY_ERROR,
                    f"[8.2.2.18] ステート '{state_name}' に{labels[child_type]}アクションが複数定義されています(1つのみ許可)",
                    child
                ))
    def _check_transition_advanced_structure(self, transition: Dict) -> None:
        """
        Transition の複雑な構造チェック (8.2.2.18)
        
        Args:
            transition: 遷移ノード
        """
        # TriggerActionMember の kind チェック
        trigger = transition.get("trigger")
        if trigger and isinstance(trigger, dict):
            trigger_kind = trigger.get("kind")
            if trigger_kind != "trigger":
                self.issues.append(LintIssue(
                    SEVERITY_ERROR,
                    f"[8.2.2.18] TriggerAction で kind = '{trigger_kind}' が設定されていますが、'trigger' である必要があります",
                    trigger
                ))
        
        # GuardExpressionMember の kind チェック
        guard = transition.get("guard")
        if guard and isinstance(guard, dict):
            guard_kind = guard.get("kind")
            if guard_kind != "guard":
                self.issues.append(LintIssue(
                    SEVERITY_ERROR,
                    f"[8.2.2.18] GuardExpression で kind = '{guard_kind}' が設定されていますが、'guard' である必要があります",
                    guard
                ))
        
        # EffectBehaviorMember の kind チェック
        effect = transition.get("effect")
        if effect and isinstance(effect, dict):
            effect_kind = effect.get("kind")
            if effect_kind != "effect":
                self.issues.append(LintIssue(
                    SEVERITY_ERROR,
                    f"[8.2.2.18] EffectBehavior で kind = '{effect_kind}' が設定されていますが、'effect' である必要があります",
                    effect
                ))


# シンボル表に入る usage の型（accept のトリガーの型にはなれない）
_TRIGGER_USAGE_TYPES = {"event_occurrence_usage", "occurrence_usage", "state_usage"}
