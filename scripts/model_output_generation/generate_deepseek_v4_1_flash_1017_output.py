#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate HTML with DeepSeek V4.1 Flash 1017 on the existing 百炼 workspace interface.

Only the model identity differs from the other 百炼 entries; endpoint, key, prompt,
token cap, thinking switch and ledger mechanics follow the same shared profile.
"""

from __future__ import annotations

from datetime import datetime

from bailian_generation import BEIJING, SCRIPTS_DIR, BailianProfile, prices, run


def deepseek_v4_1_flash_1017_price(timestamp: datetime, prompt_tokens: int) -> tuple[str, dict]:
    """CNY per million tokens; same flash tier/rule as deepseek-v4-flash-0731.

    The official price page does not yet list this checkpoint; the pricing fields
    therefore reuse the verified flash rule and are recorded as an estimate.
    """
    hour = timestamp.astimezone(BEIJING).hour
    if 8 <= hour < 22:
        return "peak", prices("3", "9")
    return "off_peak", prices("1.5", "4.5")


PROFILE = BailianProfile(
    label="deepseek-v4.1-flash-1017",
    env_path=SCRIPTS_DIR / ".env.deepseek_v4_1_flash_1017",
    usage_dir_name="usage_records_deepseek_v4_1_flash_1017",
    default_output_name="case-{case_num}-deepseek-v4.1-flash-1017.html",
    price_rule=deepseek_v4_1_flash_1017_price,
    pricing_version="2026-10-21-flash-tier-assumed",
    pricing_source="https://help.aliyun.com/zh/model-studio/model-pricing",
    default_max_tokens=32768,
    extra_body={"enable_thinking": False},
)


if __name__ == "__main__":
    raise SystemExit(run(PROFILE))
