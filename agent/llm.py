"""
LLM 客户端封装 — 兼容 OpenAI 格式的 API（OpenAI、DeepSeek、Ollama 等）
"""

import os
import json
from typing import Optional
import requests


class LLMClient:
    """轻量 LLM 客户端，支持任意 OpenAI 兼容接口"""

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
    ):
        self.api_key = api_key or os.getenv("LLM_API_KEY", "")
        self.base_url = (base_url or os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")).rstrip("/")
        self.model = model or os.getenv("LLM_MODEL", "gpt-4o-mini")

    def chat(self, messages: list, temperature: float = 0.3, max_tokens: int = 4096) -> str:
        """调用 LLM 并返回文本回复"""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        resp = requests.post(
            f"{self.base_url}/chat/completions",
            headers=headers,
            json=payload,
            timeout=120,
        )
        if resp.status_code != 200:
            raise RuntimeError(
                f"LLM API 错误 [{resp.status_code}]: {resp.text[:300]}"
            )
        return resp.json()["choices"][0]["message"]["content"]

    def chat_with_tools(
        self,
        messages: list,
        tools: list,
        temperature: float = 0.3,
    ) -> dict:
        """调用 LLM 并返回可能包含 tool_calls 的完整响应"""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "tools": tools,
        }

        resp = requests.post(
            f"{self.base_url}/chat/completions",
            headers=headers,
            json=payload,
            timeout=120,
        )
        if resp.status_code != 200:
            raise RuntimeError(
                f"LLM API 错误 [{resp.status_code}]: {resp.text[:300]}"
            )
        return resp.json()["choices"][0]["message"]
