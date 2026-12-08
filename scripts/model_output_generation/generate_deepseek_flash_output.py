#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate HTML with DeepSeek V4 Flash 0731 on the existing 百炼 workspace interface."""

from __future__ import annotations

from datetime import datetime

from bailian_generation import BEIJING, SCRIPTS_DIR, BailianProfile, prices, run


def deepseek_flash_price(timestamp: datetime, prompt_tokens: int) -> tuple[str, dict]:
    """CNY per million tokens, Beijing region list prices checked 2026-10-20."""
    hour = timestamp.astimezone(BEIJING).hour
    if 8 <= hour < 22:
        return "peak", prices("3", "9")
    return "off_peak", prices("1.5", "4.5")


PROFILE = BailianProfile(
    label="deepseek-v4-flash-0731",
    env_path=SCRIPTS_DIR / ".env.deepseek_flash",
    usage_dir_name="usage_records_deepseek_v4_flash_0731",
    default_output_name="case-{case_num}-deepseek-v4-flash-0731.html",
    price_rule=deepseek_flash_price,
    pricing_version="2026-10-20-bailian-cn-beijing",
    pricing_source="https://help.aliyun.com/zh/model-studio/model-pricing",
    default_max_tokens=32768,
    extra_body={"enable_thinking": False},
)


if __name__ == "__main__":
    raise SystemExit(run(PROFILE))
