from __future__ import annotations

import json
import os
from typing import AsyncIterator

import httpx

from .config import Provider, load_config


class ProviderError(Exception):
    def __init__(self, message: str, status_code: int | None = None) -> None:
        self.status_code = status_code
        super().__init__(message)


def _api_key(name: str) -> str:
    key = os.environ.get(name)
    if not key:
        raise ProviderError(
            f"Missing {name} environment variable. "
            f"Set it with: export {name}=your-api-key"
        )
    return key


async def stream_openai(
    messages: list[dict],
    model: str,
    temperature: float,
    max_tokens: int,
) -> AsyncIterator[str]:
    key = _api_key("OPENAI_API_KEY")
    async with httpx.AsyncClient(timeout=120) as client:
        async with client.stream(
            "POST",
            "https://api.openai.com/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json",
            },
            json={
                "model": model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "stream": True,
            },
        ) as resp:
            if resp.status_code != 200:
                body = await resp.aread()
                raise ProviderError(body.decode(), resp.status_code)
            async for line in resp.aiter_lines():
                if line.startswith("data: "):
                    data = line[6:]
                    if data.strip() == "[DONE]":
                        break
                    try:
                        chunk = json.loads(data)
                        delta = chunk.get("choices", [{}])[0].get("delta", {})
                        content = delta.get("content", "")
                        if content:
                            yield content
                    except json.JSONDecodeError:
                        continue


async def stream_anthropic(
    messages: list[dict],
    model: str,
    temperature: float,
    max_tokens: int,
) -> AsyncIterator[str]:
    key = _api_key("ANTHROPIC_API_KEY")
    system = ""
    if messages and messages[0].get("role") == "system":
        system = messages.pop(0)["content"]
    async with httpx.AsyncClient(timeout=120) as client:
        async with client.stream(
            "POST",
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json={
                "model": model,
                "messages": messages,
                "system": system,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "stream": True,
            },
        ) as resp:
            if resp.status_code != 200:
                body = await resp.aread()
                raise ProviderError(body.decode(), resp.status_code)
            async for line in resp.aiter_lines():
                if not line.startswith("data: "):
                    continue
                data = line[6:]
                try:
                    chunk = json.loads(data)
                    if chunk.get("type") == "content_block_delta":
                        delta = chunk.get("delta", {})
                        text = delta.get("text", "")
                        if text:
                            yield text
                except json.JSONDecodeError:
                    continue


async def stream_ollama(
    messages: list[dict],
    model: str,
    temperature: float,
    max_tokens: int,
) -> AsyncIterator[str]:
    host = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
    async with httpx.AsyncClient(timeout=120) as client:
        async with client.stream(
            "POST",
            f"{host}/api/chat",
            json={
                "model": model,
                "messages": messages,
                "stream": True,
                "options": {
                    "temperature": temperature,
                    "num_predict": max_tokens,
                },
            },
        ) as resp:
            if resp.status_code != 200:
                body = await resp.aread()
                raise ProviderError(body.decode(), resp.status_code)
            async for line in resp.aiter_lines():
                if not line.strip():
                    continue
                try:
                    chunk = json.loads(line)
                    content = chunk.get("message", {}).get("content", "")
                    if content:
                        yield content
                except json.JSONDecodeError:
                    continue


PROVIDERS = {
    "openai": stream_openai,
    "anthropic": stream_anthropic,
    "ollama": stream_ollama,
}


def get_available_providers() -> dict[str, str]:
    available = {}
    if os.environ.get("OPENAI_API_KEY"):
        available["openai"] = "OpenAI"
    if os.environ.get("ANTHROPIC_API_KEY"):
        available["anthropic"] = "Anthropic"
    try:
        resp = httpx.get(
            os.environ.get("OLLAMA_HOST", "http://localhost:11434") + "/api/tags",
            timeout=2,
        )
        if resp.status_code == 200:
            available["ollama"] = "Ollama (local)"
    except Exception:
        pass
    return available


async def stream_response(
    messages: list[dict],
    provider: Provider | None = None,
) -> AsyncIterator[str]:
    config = load_config()
    provider = provider or config["provider"]
    if provider not in PROVIDERS:
        raise ProviderError(f"Unknown provider: {provider}. Choose from: {', '.join(PROVIDERS)}")
    model = config["model"].get(provider, DEFAULT_MODELS.get(provider, "gpt-4o-mini"))
    temperature = config["temperature"]
    max_tokens = config["max_tokens"]
    async for chunk in PROVIDERS[provider](
        messages, model, temperature, max_tokens
    ):
        yield chunk


DEFAULT_MODELS = {
    "openai": "gpt-4o-mini",
    "anthropic": "claude-3-5-haiku-latest",
    "ollama": "llama3.2",
}
