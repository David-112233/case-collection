#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate HTML with Kimi K3 on the existing 百炼 workspace interface."""

from __future__ import annotations

from datetime import datetime

from bailian_generation import SCRIPTS_DIR, BailianProfile, prices, run


def kimi_k3_price(timestamp: datetime, prompt_tokens: int) -> tuple[str, dict]:
    """CNY per million tokens, Beijing region list prices checked 2026-10-20."""
    return "standard", prices("20", "100")


PROFILE = BailianProfile(
    label="kimi-k3",
    env_path=SCRIPTS_DIR / ".env.kimi_k3",
    usage_dir_name="usage_records_kimi_k3",
    default_output_name="case-{case_num}-kimi-k3.html",
    price_rule=kimi_k3_price,
    pricing_version="2026-10-20-bailian-cn-beijing",
    pricing_source="https://help.aliyun.com/zh/model-studio/model-pricing",
    default_max_tokens=32768,
    extra_body={"enable_thinking": False},
)


if __name__ == "__main__":
    raise SystemExit(run(PROFILE))
