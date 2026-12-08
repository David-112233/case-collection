#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate case-XXX-qwen3.8-max.html with qwen3.8-max (non-thinking) on the 百炼 workspace."""

from __future__ import annotations

from datetime import datetime

from bailian_generation import SCRIPTS_DIR, BailianProfile, prices, run


def qwen_price(timestamp: datetime, prompt_tokens: int) -> tuple[str, dict]:
    """Single tier for 0 < input <= 1M tokens; listed price before console promotions."""
    return "input_le_1m", prices("12", "36")


PROFILE = BailianProfile(
    label="qwen3.8-max",
    env_path=SCRIPTS_DIR / ".env.qwen",
    usage_dir_name="usage_records_qwen3_8_max",
    default_output_name="case-{case_num}-qwen3.8-max.html",
    price_rule=qwen_price,
    pricing_version="2026-10-19-bailian-cn-beijing",
    pricing_source="https://help.aliyun.com/zh/model-studio/model-pricing",
    default_max_tokens=32768,
    # Keep the non-thinking mode used by the earlier Qwen entries.
    extra_body={"enable_thinking": False},
)


if __name__ == "__main__":
    raise SystemExit(run(PROFILE))
