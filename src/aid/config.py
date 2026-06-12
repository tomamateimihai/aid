from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Literal

Provider = Literal["openai", "anthropic", "ollama", "google"]

DEFAULT_CONFIG = {
    "provider": "openai",
    "model": {
        "openai": "gpt-4o-mini",
        "anthropic": "claude-3-5-haiku-latest",
        "ollama": "llama3.2",
        "google": "gemini-2.0-flash",
    },
    "temperature": 0.3,
    "max_tokens": 4096,
    "system_prompt": "You are a helpful terminal assistant. Answer concisely and accurately. When asked about code, provide complete working solutions. When explaining errors, be precise about the cause and fix.",
    "stream": True,
}


def config_path() -> Path:
    xdg = os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")
    return Path(xdg) / "aid" / "config.json"


def load_config() -> dict:
    path = config_path()
    if path.exists():
        return {**DEFAULT_CONFIG, **json.loads(path.read_text())}
    return dict(DEFAULT_CONFIG)


def save_config(config: dict) -> None:
    path = config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(config, indent=2))
