from __future__ import annotations

import asyncio
import sys
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.live import Live
from rich.markdown import Markdown
from rich.panel import Panel
from rich.prompt import Prompt
from rich.spinner import Spinner
from rich.table import Table

from .config import Provider, load_config, save_config
from .providers import (
    ProviderError,
    get_available_providers,
    stream_response,
)

app = typer.Typer(
    name="aid",
    help="Your terminal AI co-pilot — pipe anything, ask anything.",
    no_args_is_help=True,
)
console = Console()
err_console = Console(stderr=True)


def _build_messages(
    prompt: str,
    context: str = "",
    system_override: str | None = None,
) -> list[dict]:
    config = load_config()
    messages: list[dict] = []
    if system_override:
        messages.append({"role": "system", "content": system_override})
    else:
        messages.append({"role": "system", "content": config["system_prompt"]})
    if context:
        messages.append({
            "role": "user",
            "content": f"Here is the context:\n\n```\n{context}\n```\n\n{prompt}",
        })
    else:
        messages.append({"role": "user", "content": prompt})
    return messages


async def _stream_and_display(
    messages: list[dict],
    provider: Provider | None = None,
    spinner_text: str = "Thinking...",
) -> str:
    config = load_config()
    if config["stream"]:
        return await _stream(messages, provider, spinner_text)
    return await _non_stream(messages, provider)


async def _stream(
    messages: list[dict],
    provider: Provider | None,
    spinner_text: str,
) -> str:
    spinner = Spinner("dots", text=spinner_text)
    content = ""
    with Live(spinner, refresh_per_second=10, console=console) as live:
        try:
            async for chunk in stream_response(messages, provider):
                content += chunk
                md = Markdown(content)
                live.update(Panel(md, border_style="blue"))
        except ProviderError as e:
            live.stop()
            err_console.print(f"[red]Error:[/red] {e}")
            raise typer.Exit(1)
    return content


async def _non_stream(
    messages: list[dict],
    provider: Provider | None,
) -> str:
    with console.status("Thinking...", spinner="dots"):
        try:
            content = ""
            async for chunk in stream_response(messages, provider):
                content += chunk
        except ProviderError as e:
            err_console.print(f"[red]Error:[/red] {e}")
            raise typer.Exit(1)
    console.print(Markdown(content))
    return content


@app.command()
def ask(
    prompt: str = typer.Argument(
        ..., help="What do you want to ask?", show_default=False
    ),
    file: Optional[Path] = typer.Option(
        None, "-f", "--file", help="Include a file as context"
    ),
    provider: Optional[Provider] = typer.Option(
        None, "-p", "--provider", help="LLM provider to use"
    ),
    copy: bool = typer.Option(
        False, "-c", "--copy", help="Copy response to clipboard"
    ),
    system: Optional[str] = typer.Option(
        None, "-s", "--system", help="Override system prompt"
    ),
) -> None:
    """Ask a question to the AI."""
    context = ""
    if file:
        if not file.exists():
            err_console.print(f"[red]File not found:[/red] {file}")
            raise typer.Exit(1)
        context = file.read_text(encoding="utf-8")

    if not sys.stdin.isatty():
        stdin_data = sys.stdin.read()
        if stdin_data.strip():
            context = (context + "\n" + stdin_data).strip()

    messages = _build_messages(prompt, context, system)
    result = asyncio.run(_stream_and_display(messages, provider))

    if copy:
        try:
            import pyperclip
            pyperclip.copy(result)
            console.print("\n[dim]✓ Copied to clipboard[/dim]")
        except Exception:
            err_console.print("[yellow]Warning: pyperclip failed to copy[/yellow]")


@app.command()
def chat(
    provider: Optional[Provider] = typer.Option(
        None, "-p", "--provider", help="LLM provider to use"
    ),
    system: Optional[str] = typer.Option(
        None, "-s", "--system", help="Override system prompt"
    ),
) -> None:
    """Start an interactive chat session."""
    config = load_config()
    spinner_text = f"Thinking ({config['provider']})..."

    history: list[dict] = []
    if system:
        history.append({"role": "system", "content": system})
    else:
        history.append({"role": "system", "content": config["system_prompt"]})

    console.print(
        Panel.fit(
            "[bold blue]aid chat[/bold blue] — type your messages. "
            "Type [red]/quit[/red] to exit, [yellow]/clear[/yellow] to reset.\n"
            f"Provider: [green]{provider or config['provider']}[/green]",
            border_style="blue",
        )
    )

    if not sys.stdin.isatty():
        stdin_data = sys.stdin.read().strip()
        if stdin_data:
            history.append({"role": "user", "content": stdin_data})
            result = asyncio.run(_stream_and_display(history, provider, spinner_text))
            history.append({"role": "assistant", "content": result})

    while True:
        try:
            user_input = Prompt.ask("[bold blue]You[/bold blue]")
        except (EOFError, KeyboardInterrupt):
            console.print("\n[yellow]Goodbye![/yellow]")
            break

        if not user_input.strip():
            continue
        if user_input.strip() == "/quit":
            break
        if user_input.strip() == "/clear":
            history = history[:1]
            console.print("[dim]Chat history cleared.[/dim]")
            continue
        if user_input.strip().startswith("/"):
            err_console.print(f"[red]Unknown command:[/red] {user_input}")
            continue

        history.append({"role": "user", "content": user_input})
        result = asyncio.run(_stream_and_display(history, provider, spinner_text))
        history.append({"role": "assistant", "content": result})


@app.command()
def review(
    provider: Optional[Provider] = typer.Option(
        None, "-p", "--provider", help="LLM provider to use"
    ),
    copy: bool = typer.Option(
        False, "-c", "--copy", help="Copy review to clipboard"
    ),
) -> None:
    """Review staged git changes."""
    import subprocess
    result = subprocess.run(
        ["git", "diff", "--cached"],
        capture_output=True, text=True, cwd=Path.cwd(),
    )
    if not result.stdout.strip():
        err_console.print("[yellow]No staged changes found. Run [bold]git add[/bold] first.[/yellow]")
        raise typer.Exit(1)

    prompt = (
        "Review the following git diff for bugs, security issues, "
        "and code quality problems. Be specific and actionable:\n\n"
        f"```diff\n{result.stdout}\n```"
    )
    messages = _build_messages(prompt)
    output = asyncio.run(_stream_and_display(messages, provider))
    if copy:
        try:
            import pyperclip
            pyperclip.copy(output)
            console.print("\n[dim]✓ Copied to clipboard[/dim]")
        except Exception:
            pass


@app.command()
def commit(
    provider: Optional[Provider] = typer.Option(
        None, "-p", "--provider", help="LLM provider to use"
    ),
    style: str = typer.Option(
        "conventional", "--style", help="Commit message style"
    ),
) -> None:
    """Generate a commit message from staged changes."""
    import subprocess
    result = subprocess.run(
        ["git", "diff", "--cached"],
        capture_output=True, text=True, cwd=Path.cwd(),
    )
    if not result.stdout.strip():
        diff_all = subprocess.run(
            ["git", "diff"],
            capture_output=True, text=True, cwd=Path.cwd(),
        )
        if not diff_all.stdout.strip():
            err_console.print("[yellow]No changes detected.[/yellow]")
            raise typer.Exit(1)
        result = diff_all

    prompt = (
        f"Generate a {style} commit message for this diff. "
        f"Format: type(scope): description\n\n"
        f"```diff\n{result.stdout}\n```"
    )
    commit_system = (
        "You generate concise, accurate git commit messages. "
        f"Use {style} commits. "
        "Output ONLY the commit message body, nothing else. "
        "First line is the summary (max 72 chars). "
        "Leave a blank line, then add bullet points for details."
    )
    messages = _build_messages(prompt, system_override=commit_system)
    output = asyncio.run(_stream_and_display(messages, provider))
    try:
        import pyperclip
        pyperclip.copy(output)
        console.print("\n[dim]✓ Copied to clipboard[/dim]")
    except Exception:
        pass


@app.command()
def config(
    key: Optional[str] = typer.Argument(
        None, help="Config key to set (e.g. provider, model.openai)"
    ),
    value: Optional[str] = typer.Argument(
        None, help="Value to set"
    ),
    show: bool = typer.Option(
        False, "--show", help="Show current configuration"
    ),
    reset: bool = typer.Option(
        False, "--reset", help="Reset configuration to defaults"
    ),
) -> None:
    """View or modify aid configuration."""
    if reset:
        from .config import DEFAULT_CONFIG
        save_config(dict(DEFAULT_CONFIG))
        console.print("[green]Configuration reset to defaults.[/green]")
        return

    if show:
        cfg = load_config()
        table = Table(title="aid configuration")
        table.add_column("Key", style="cyan")
        table.add_column("Value", style="green")
        for k, v in cfg.items():
            if isinstance(v, dict):
                for sk, sv in v.items():
                    table.add_row(f"{k}.{sk}", str(sv))
            else:
                table.add_row(k, str(v))
        console.print(table)
        return

    if key and value:
        cfg = load_config()
        if "." in key:
            section, subkey = key.split(".", 1)
            if section in cfg and isinstance(cfg[section], dict):
                cfg[section][subkey] = _coerce(value)
            else:
                err_console.print(f"[red]Invalid key:[/red] {key}")
                raise typer.Exit(1)
        else:
            cfg[key] = _coerce(value)
        save_config(cfg)
        console.print(f"[green]Set[/green] {key} = {value}")
        return

    available = get_available_providers()
    if available:
        console.print("\n[bold]Available providers:[/bold]")
        for prov, name in available.items():
            console.print(f"  [green]{prov}[/green] — {name}")
    else:
        console.print("[yellow]No API keys configured. Set OPENAI_API_KEY or ANTHROPIC_API_KEY.[/yellow]")

    cfg = load_config()
    current = cfg.get("provider", "unknown")
    console.print(f"\nCurrent provider: [blue]{current}[/blue]")
    console.print("Run [bold]aid config --show[/bold] to see all settings.")


@app.command()
def version() -> None:
    """Show version information."""
    from importlib.metadata import version as get_version
    try:
        ver = get_version("aid-terminal")
    except Exception:
        ver = "0.1.0"
    console.print(f"[bold]aid[/bold] version [green]{ver}[/green]")


def _coerce(v: str):
    if v.lower() in ("true", "yes"):
        return True
    if v.lower() in ("false", "no"):
        return False
    try:
        return int(v)
    except ValueError:
        pass
    try:
        return float(v)
    except ValueError:
        pass
    return v


if __name__ == "__main__":
    app()
