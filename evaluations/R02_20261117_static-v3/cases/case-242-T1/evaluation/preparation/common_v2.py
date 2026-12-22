"""Shared settings for the manual_v2 rules of case-238..242 (2026-12-22).

Rong 2026-12-22 04:26 UTC: "好，按这16条修改规则草稿，其他条件和input.json也可以修改，修改的最终目的就是让规则检验模型是否能够
通过需求、常识和可以通过查找资料获取的知识来完成任务。然后开始进行完整的自动化评测流程。但是注意：这次由你来作为评测Judge，
不要调用API进行Judge……" The rules are revised from manual_v1 (kept unchanged) and frozen on these words before any model
output is read; the module caps are duet's 2026-12-08 proposal, which the user did not change.
"""
USER_WORDS = ("好，按这16条修改规则草稿，其他条件和input.json也可以修改，修改的最终目的就是让规则检验模型是否能够通过需求、常识和可以通过"
              "查找资料获取的知识来完成任务。然后开始进行完整的自动化评测流程。")
FREEZE = {"status": "FROZEN_BY_USER_INSTRUCTION", "date": "2026-12-22", "user_words": USER_WORDS,
          "before_outputs": True,
          "note": "按用户原话冻结后才读取任何模型输出；模块上限用 duet 2026-12-08 的提议（用户未另定），看到输出后不改。"
                  "本轮 Judge 由 Claude（Agent）逐条担任，不调用 Judge API（用户原话）。"}
COMMON = dict(
    revision="manual_v2", rule_status="FROZEN_BY_USER_INSTRUCTION", input_status="input_approved", review_date="2026-12-22",
    revision_history=[{"revision": "manual_v1", "date": "2026-12-08", "note": "按旧 input（v1/v2）写的草稿，保留在 rules_drafts/manual_v1/。"},
                      {"revision": "manual_v2", "date": "2026-12-22",
                       "note": "按 input v3 重写引文；删去用户 12-22 确认的“原文、常识和可查资料都推不出”的条件；删去“没有其他内容”这类废话条件；"
                               "forbidden 清空后，无动画、无滚动条等改由 business/layout 的原文承担。"}],
    cap_status="duet 2026-12-08 提议，用户 2026-12-22 要求直接完整评测、未另定，按提议冻结；看到输出后不改",
    freeze=FREEZE,
    draft_checked=["source quotes are exact substrings of input v3", "every condition traceable to input text, common sense or public knowledge",
                   "parallel-member merging", "module caps sum to 10", "check_rules.py structural check"],
    draft_not_performed=["release package / target binding (user: Claude judges directly)", "Judge API (user: not used)"],
)
INTRO = ("2026-12-22，duet 按 Rong 的指示把 manual_v1 改为 manual_v2，并按 Rong 原话冻结：“{}”。冻结在读取任何模型输出之前。"
         "本轮由 Claude 逐条判定，不调用 Judge API。").format(USER_WORDS)
