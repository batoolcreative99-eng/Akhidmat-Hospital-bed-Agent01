"""Terminal chat. Run: python -m src.cli"""
import asyncio

from rich.console import Console
from rich.markdown import Markdown

from src.agent import Deps, create_agent
from src.excel_store import ExcelStore
from src.settings import get_settings

console = Console()


async def main() -> None:
    settings = get_settings()
    agent = create_agent(settings)
    deps = Deps(store=ExcelStore(settings.excel_path))
    history = []
    console.print("[bold cyan]Hospital Bed Manager[/] - type 'clear' to reset, 'exit' to quit\n")
    while True:
        text = console.input("[bold green]You:[/] ").strip()
        if text.lower() in ("exit", "quit"):
            break
        if text.lower() == "clear":
            history = []
            console.print("[dim]conversation cleared[/]")
            continue
        if not text:
            continue
        try:
            result = await agent.run(text, deps=deps, message_history=history)
        except Exception as e:  # network, bad key, etc.
            console.print(f"[red]Error:[/] {e}")
            continue
        history = result.all_messages()
        console.print("[bold blue]Assistant:[/]")
        console.print(Markdown(result.output))
        console.print()


if __name__ == "__main__":
    asyncio.run(main())
