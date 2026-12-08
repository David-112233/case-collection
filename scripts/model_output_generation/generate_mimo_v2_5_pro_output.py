#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate HTML with MiMo V2.5 Pro on the existing 百炼 workspace interface."""

from __future__ import annotations

from datetime import datetime

from bailian_generation import SCRIPTS_DIR, BailianProfile, prices, run


def mimo_v2_5_pro_price(timestamp: datetime, prompt_tokens: int) -> tuple[str, dict]:
    """CNY per million tokens, Beijing region list prices checked 2026-10-20."""
    if prompt_tokens <= 256 * 1024:
        return "input_le_256k", prices("7", "21")
    return "input_gt_256k", prices("14", "42")


PROFILE = BailianProfile(
    label="xiaomi/mimo-v2.5-pro",
    env_path=SCRIPTS_DIR / ".env.mimo_v2_5_pro",
    usage_dir_name="usage_records_mimo_v2_5_pro",
    default_output_name="case-{case_num}-mimo-v2.5-pro.html",
    price_rule=mimo_v2_5_pro_price,
    pricing_version="2026-10-20-bailian-cn-beijing",
    pricing_source="https://help.aliyun.com/zh/model-studio/model-pricing",
    default_max_tokens=32768,
    extra_body={"enable_thinking": False},
    # Verified on the workspace connectivity test: the response omits xiaomi/.
    response_model_aliases=("mimo-v2.5-pro",),
)


if __name__ == "__main__":
    raise SystemExit(run(PROFILE))
