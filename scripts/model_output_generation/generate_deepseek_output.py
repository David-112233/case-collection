#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate case-XXX-deepseek-v4-pro-0813.html with deepseek-v4-pro-0813 on the 百炼 workspace."""

from __future__ import annotations

from datetime import datetime

from bailian_generation import BEIJING, SCRIPTS_DIR, BailianProfile, prices, run


def deepseek_price(timestamp: datetime, prompt_tokens: int) -> tuple[str, dict]:
    """Peak 08:00–22:00 Beijing time, off-peak otherwise; no context-length tiers."""
    hour = timestamp.astimezone(BEIJING).hour
    if 8 <= hour < 22:
        return "peak", prices("9", "27")
    return "off_peak", prices("4.5", "13.5")


PROFILE = BailianProfile(
    label="deepseek-v4-pro-0813",
    env_path=SCRIPTS_DIR / ".env.deepseek_v4_pro_0813",
    usage_dir_name="usage_records_deepseek_v4_pro_0813",
    default_output_name="case-{case_num}-deepseek-v4-pro-0813.html",
    price_rule=deepseek_price,
    pricing_version="2026-10-19-bailian-cn-beijing",
    pricing_source="https://help.aliyun.com/zh/model-studio/model-pricing",
    default_max_tokens=65536,
    extra_body={"enable_thinking": False},
)


if __name__ == "__main__":
    raise SystemExit(run(PROFILE))
