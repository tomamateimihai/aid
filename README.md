<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://img.shields.io/badge/aid-⎪_terminal_ai_copilot-8A2BE2?style=for-the-badge&labelColor=1a1a2e">
  <img alt="aid — terminal AI copilot" src="https://img.shields.io/badge/aid-⎪_terminal_ai_copilot-8A2BE2?style=for-the-badge&labelColor=ffffff">
</picture>

<div align="center">

**Your terminal AI co-pilot. Pipe anything, ask anything.**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/downloads/)
[![Downloads](https://img.shields.io/badge/dynamic/json?url=https://pypistats.org/api/packages/aid-terminal/recent?period=total&label=Downloads&query=data.last_day&color=8A2BE2)](#)

```bash
pip install aid-terminal
cat error.log | aid "debug this"      # ← real-time streaming
git diff | aid "review this"          # ← code review
aid "explain quantum computing" -f main.py  # ← with file context
aid chat                              # ← interactive mode
```

</div>

---

## Why aid?

Every developer has the same workflow:
1. Copy error/output from terminal
2. Open ChatGPT/Claude
3. Paste, wait, copy result
4. Paste back into terminal

**aid eliminates steps 2-4.** Your terminal + LLM = one fluid interface.

### What makes aid different

| Feature | aid | Others |
|---------|-----|--------|
| **Streaming** | Real-time token-by-token | Most don't |
| **Multiple providers** | OpenAI, Anthropic, Ollama, Google | Usually locked |
| **Piping-first** | `\| aid "..."` is the primary UX | Awkward file passing |
| **File context** | `-f file.py` auto-includes | Manual copy-paste |
| **Chat mode** | Persistent sessions | One-shot only |
| **Beautiful output** | Rich markdown rendering | Plain text |
| **Code review** | `aid review` built-in | Separate tool needed |
| **Commit messages** | `aid commit` built-in | Separate tool needed |

## Quick start

### 1. Install

```bash
pip install aid-terminal
```

### 2. Set your API key

```bash
export OPENAI_API_KEY="sk-..."          # OpenAI (default)
export ANTHROPIC_API_KEY="sk-ant-..."   # Or Anthropic
```

Or use local models:

```bash
ollama pull llama3.2
aid config provider ollama
```

### 3. Use it

```bash
# Debug an error
npm run build 2>&1 | aid "what went wrong?"

# Explain code
aid "explain this function" -f src/server.py

# Review changes before committing
git diff | aid review

# Generate a commit message
git add . && aid commit

# Interactive chat
aid chat

# Copy response to clipboard
aid "generate a regex for emails" -c
```

## Commands

### `aid "prompt"` — Ask anything

The core command. Pipe data or reference files:

```bash
# Pipe from any command
curl -s https://api.github.com/repos/python/cpython | aid "summarize this repo"

# Include a file
aid "find bugs in this" -f src/core.py

# Use a specific provider
aid "explain this error" -p anthropic

# Copy result to clipboard
aid "give me a docker compose for postgres + redis" -c

# Override system prompt
aid "translate to french" -s "You are a translator. Output only the translation."
```

### `aid review` — Code review

Reviews your staged git changes:

```bash
git add src/
aid review                    # Review staged changes
git diff | aid review         # Or pipe any diff
aid review -p anthropic -c    # Use Claude, copy result
```

### `aid commit` — Commit messages

Generates conventional commit messages from your changes:

```bash
git add -A
aid commit                    # Generate + copy to clipboard
git commit -m "$(pbpaste)"    # On macOS
git commit -m "$(xclip -o)"   # On Linux
```

### `aid chat` — Interactive mode

Persistent conversation with context:

```bash
aid chat
# You: explain decorators in python
# [AI responds with markdown]
# You: show me a real-world example
# [AI continues the conversation]
# You: /clear  — reset history
# You: /quit   — exit
```

Pipe into chat mode:

```bash
cat main.py | aid chat
# "You" prompt appears with the file content as context
```

### `aid config` — Configuration

```bash
aid config                   # Show available providers + current
aid config --show            # Full config dump
aid config provider ollama   # Switch to local models
aid config model.openai gpt-4  # Change model
aid config temperature 0.7   # Adjust creativity
aid config --reset           # Back to defaults
```

## Configuration

aid looks for `~/.config/aid/config.json`:

```json
{
  "provider": "openai",
  "model": {
    "openai": "gpt-4o-mini",
    "anthropic": "claude-3-5-haiku-latest",
    "ollama": "llama3.2",
    "google": "gemini-2.0-flash"
  },
  "temperature": 0.3,
  "max_tokens": 4096,
  "system_prompt": "You are a helpful terminal assistant...",
  "stream": true
}
```

Set via `aid config set <key> <value>` or edit the file directly.

## Providers

| Provider | Env Variable | Models |
|----------|-------------|--------|
| **OpenAI** | `OPENAI_API_KEY` | gpt-4o, gpt-4o-mini, o3-mini |
| **Anthropic** | `ANTHROPIC_API_KEY` | claude-3-5-sonnet, claude-3-5-haiku |
| **Ollama (local)** | `OLLAMA_HOST` (optional) | llama3.2, mistral, codellama |
| **Google** | `GEMINI_API_KEY` | gemini-2.0-flash, gemini-2.0-pro |

## Why "aid"?

Because it's short, memorable, and that's what it does — **a**rtificial **i**ntelligence in your terminal, ready to help. Three letters. One purpose.

## Tips & tricks

```bash
# Explain any command before running it
aid "what does this do?" -f deploy.sh

# Generate a Dockerfile
aid "create a Dockerfile for a Python FastAPI app with uv" -c

# Debug CI failures
aid "why did this test fail?" -f pytest-output.log

# Write unit tests for a file
aid "write pytest tests for this" -f src/calculator.py -c

# Refactor code
aid "refactor this to use async/await" -f src/sync_client.py

# Generate a regex
aid "regex to match US phone numbers" -c

# Create a gitignore
aid "generate a .gitignore for a Python project with virtualenv" -c

# Summarize a URL
curl -sL https://example.com/docs | aid "summarize this page"

# Translate error messages
cargo build 2>&1 | aid "translate this rust error to plain english"
```

## Authentication

aid never stores your API keys. Keys are read from environment variables at runtime. This is more secure and follows the principle of least persistence.

## Development

```bash
git clone https://github.com/yourusername/aid
cd aid
pip install -e ".[dev]"
```

## Tests

```bash
pytest
```

## License

MIT © [Mathew](https://github.com/yourusername)
