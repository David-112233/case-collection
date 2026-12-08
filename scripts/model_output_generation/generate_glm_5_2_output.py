#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate HTML with GLM 5.2 on the existing 百炼 workspace interface."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from bailian_generation import SCRIPTS_DIR, BailianProfile, run


def glm_5_2_price(timestamp: datetime, prompt_tokens: int) -> tuple[str, dict]:
    """CNY per million tokens, Beijing region list prices checked 2026-10-20."""
    return "standard", {"input": Decimal("8"), "cached_input": Decimal("2"), "output": Decimal("28")}


PROFILE = BailianProfile(
    label="glm-5.2",
    env_path=SCRIPTS_DIR / ".env.glm_5_2",
    usage_dir_name="usage_records_glm_5_2",
    default_output_name="case-{case_num}-glm-5.2.html",
    price_rule=glm_5_2_price,
    pricing_version="2026-10-20-glm-model-page",
    pricing_source="https://help.aliyun.com/zh/model-studio/glm-5-2",
    default_max_tokens=131072,
    extra_body={"enable_thinking": False},
)


if __name__ == "__main__":
    raise SystemExit(run(PROFILE))
