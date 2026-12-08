#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""OpenAI-compatible chat client and scripts/.env loader."""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from openai import OpenAI


ENV_FILE = Path(__file__).resolve().parents[1] / ".env"


def load_script_env(path: Path = ENV_FILE) -> None:
    """Load KEY=VALUE pairs while letting real environment variables win."""
    if not path.exists():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            os.environ.setdefault(key, value)


load_script_env()


@dataclass(frozen=True)
class LLMSettings:
    model_name: str
    base_url: str
    api_key: str
    timeout_seconds: float = 120.0
    max_retries: int = 3
    temperature: float = 0.0
    json_mode: bool = True
    provider: str | None = None

    @classmethod
    def from_env(
        cls,
        *,
        model_name: str | None = None,
        base_url: str | None = None,
        timeout_seconds: float = 120.0,
        max_retries: int = 3,
        json_mode: bool = True,
    ) -> "LLMSettings":
        resolved_model = model_name or os.getenv("LLM_MODEL_NAME", "")
        resolved_base = base_url or os.getenv("LLM_BASE_URL", "")
        api_key = os.getenv("LLM_API_KEY", "")
        provider = os.getenv("LLM_PROVIDER", "").strip() or None
        if not resolved_model:
            raise ValueError("请在 scripts/.env 中填写 LLM_MODEL_NAME")
        if not resolved_base:
            raise ValueError("请在 scripts/.env 中填写 LLM_BASE_URL")
        if not api_key:
            raise ValueError("请在 scripts/.env 中填写 LLM_API_KEY")
        return cls(
            model_name=resolved_model,
            base_url=resolved_base.rstrip("/"),
            api_key=api_key,
            timeout_seconds=timeout_seconds,
            max_retries=max_retries,
            json_mode=json_mode,
            provider=provider,
        )


@dataclass(frozen=True)
class CompletionResult:
    """Text plus provider metadata for callers that need usage accounting."""

    content: str
    model: str
    created: int | None
    response_id: str | None
    finish_reason: str | None
    usage: dict[str, Any]
    request_parameters: dict[str, Any]
    status_code: int | None
    request_id: str | None
    response_length: int
    raw_response: str | None


class LLMResponseError(RuntimeError):
    """API failure with sanitized transport diagnostics for pipeline reports."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        request_id: str | None = None,
        raw_body: str | None = None,
        response_headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.request_id = request_id
        self.raw_body = raw_body
        self.response_headers = response_headers or {}
        self.timestamp = datetime.now(timezone.utc).isoformat()


class OpenAICompatibleChatClient:
    def __init__(self, settings: LLMSettings):
        self.settings = settings
        self.client = OpenAI(
            api_key=settings.api_key,
            base_url=settings.base_url,
            timeout=settings.timeout_seconds,
            max_retries=settings.max_retries,
        )

    def complete_with_usage(
        self,
        prompt: str,
        request_overrides: dict[str, Any] | None = None,
        image_data_urls: list[str] | None = None,
        image_detail: str = "high",
    ) -> CompletionResult:
        user_content: str | list[dict[str, Any]] = prompt
        if image_data_urls:
            user_content = [{"type": "text", "text": prompt}]
            user_content.extend(
                {"type": "image_url", "image_url": {"url": url, "detail": image_detail}}
                for url in image_data_urls
            )
        request = {
            "model": self.settings.model_name,
            "messages": [{"role": "user", "content": user_content}],
            "temperature": self.settings.temperature,
        }
        if self.settings.json_mode:
            request["response_format"] = {"type": "json_object"}
        if request_overrides:
            overrides = dict(request_overrides)
            override_extra_body = overrides.pop("extra_body", None)
            request.update(overrides)
            if override_extra_body:
                request.setdefault("extra_body", {}).update(override_extra_body)
        if self.settings.provider:
            request.setdefault("extra_body", {})["provider"] = {
                "only": [self.settings.provider],
                "allow_fallbacks": False,
            }

        raw_response = None
        try:
            raw_response = self.client.chat.completions.with_raw_response.create(**request)
            response = raw_response.parse()
        except Exception as exc:
            status_code = getattr(raw_response, "status_code", None) or getattr(exc, "status_code", None)
            headers_obj = getattr(raw_response, "headers", None) or getattr(getattr(exc, "response", None), "headers", None)
            headers = dict(headers_obj) if headers_obj is not None else {}
            request_id = headers.get("x-request-id") or headers.get("request-id") or getattr(exc, "request_id", None)
            raw_body = None
            response_obj = raw_response or getattr(exc, "response", None)
            if response_obj is not None:
                try:
                    raw_body = response_obj.text
                except Exception:
                    raw_body = None
            raise LLMResponseError(
                str(exc),
                status_code=status_code,
                request_id=request_id,
                raw_body=raw_body,
                response_headers=headers,
            ) from exc
        content = response.choices[0].message.content
        if not isinstance(content, str) or not content.strip():
            raise RuntimeError("模型返回内容为空")
        usage = response.usage.model_dump() if response.usage is not None else {}
        response_headers = dict(raw_response.headers)
        request_id = (
            response_headers.get("x-request-id")
            or response_headers.get("request-id")
            or getattr(response, "id", None)
        )
        raw_response_text = raw_response.text
        return CompletionResult(
            content=content,
            model=response.model or self.settings.model_name,
            created=getattr(response, "created", None),
            response_id=getattr(response, "id", None),
            finish_reason=getattr(response.choices[0], "finish_reason", None),
            usage=usage,
            request_parameters={
                key: value
                for key, value in request.items()
                if key not in {"messages"}
            },
            status_code=raw_response.status_code,
            request_id=request_id,
            response_length=len(content),
            raw_response=raw_response_text,
        )

    def complete(self, prompt: str) -> str:
        """Compatibility wrapper for business flows that only need response text."""
        return self.complete_with_usage(prompt).content
