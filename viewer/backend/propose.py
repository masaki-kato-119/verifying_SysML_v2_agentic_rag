"""LLM に変更の提案を作らせる（F6、MODELING_FEATURE_PLAN.md）。

F4 の流れ（書く → 検証 → 直す）を、提案に対して回す: 提案を全部当ててみて、当てられない・指摘が増える・範囲の外を
変える、のどれかなら、理由を返して直させる。往復は `MAX_ROUNDS` 回まで。残った問題は隠さずに返す（採るかどうかは
人が決める）。モデルと鍵は explain.py と同じ（`VIEWER_LLM_MODEL`・`OPENAI_API_KEY`）。
"""

from __future__ import annotations

import os
from typing import Any, Dict, List, Sequence

from viewer.backend.explain import _DEFAULT_LLM_MODEL
from viewer.proposals import ProposalError, build_request, preview, read_proposals

MAX_ROUNDS = 3
_SYSTEM_PROMPT = "あなたは SysML v2 のモデルの変更を提案するアシスタントです。答えは、頼まれた形の JSON だけにします。"


def _problems(text: str, proposal: Dict, element_ids: Sequence[str]) -> List[str]:
    """提案を全部当てたときの問題。空なら、そのまま人に見せられる。"""
    changes = [c["change"] for c in proposal["changes"]]
    result = preview(text, changes, range(len(changes)), element_ids=element_ids)
    problems = [f"変更 {n + 1} は、変えてよい範囲の外です" for n in result.get("outside_scope", [])]
    if result["error"] is not None:
        return [f"変更を当てられません: {result['error']}"] + problems
    if result["text"] == text:
        problems.append("当ててもテキストが変わりません")
    return problems + [f"当てると指摘が増えます: [{f['severity']}] {f['message']}" for f in result["findings"]["added"]]


def propose(text: str, intent: str, element_ids: Sequence[str] = (), avoid: Sequence[str] = ()) -> Dict[str, Any]:
    """Returns:
        {"available": True, "proposal": {...}, "problems": [残った問題], "rounds": 往復の数, "tokens": 使った数}
        {"available": False, "error": str}（鍵が無い・呼び出しの失敗・提案として読めない）
    """
    if not intent.strip():
        return {"available": False, "error": "頼みたいことを書いてください"}
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        return {"available": False, "error": "OPENAI_API_KEYが設定されていません"}
    try:
        messages = [{"role": "system", "content": _SYSTEM_PROMPT},
                    {"role": "user", "content": build_request(text, intent, element_ids, avoid)}]
    except ProposalError as e:
        return {"available": False, "error": str(e)}

    best = None
    tokens = rounds = 0
    error = ""
    try:
        from openai import OpenAI  # 遅延 import（explain.py と同じ）

        client = OpenAI(api_key=api_key)
        while rounds < MAX_ROUNDS:
            rounds += 1
            response = client.chat.completions.create(
                model=os.environ.get("VIEWER_LLM_MODEL", _DEFAULT_LLM_MODEL),
                messages=messages,
                reasoning_effort="low",
                max_completion_tokens=8000,
            )
            tokens += response.usage.total_tokens if response.usage else 0
            answer = response.choices[0].message.content or ""
            try:
                proposal = read_proposals(answer)[0]
                problems = _problems(text, proposal, element_ids)
            except ProposalError as e:
                proposal, problems = None, [str(e)]
                error = str(e)
            if proposal is not None and (best is None or len(problems) < len(best["problems"])):
                best = {"proposal": proposal, "problems": problems}
            if not problems:
                break
            messages += [{"role": "assistant", "content": answer},
                         {"role": "user", "content": "次の問題を直して、提案の全体をもう一度、同じ形の JSON で答えてください。\n\n"
                          + "\n".join(f"- {p}" for p in problems)}]
    except Exception as e:  # noqa: BLE001 - 外部 API の境界（explain.py と同じ）。それまでの提案があれば、それを返す
        error = str(e)
    if best is None:
        return {"available": False, "error": error}
    return {"available": True, **best, "rounds": rounds, "tokens": tokens}
