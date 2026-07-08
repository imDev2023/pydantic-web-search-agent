"""Command-line interface for the web search agent.

Usage:
    python -m web_search_agent "your question here"
    python -m web_search_agent --interactive

If no question is supplied, an interactive prompt loop is started.
"""

from __future__ import annotations

import argparse
import asyncio

from pydantic import ValidationError

from .agent import run_agent
from .settings import Settings, load_settings


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser for the CLI.

    Returns:
        argparse.ArgumentParser: The configured parser.
    """
    parser = argparse.ArgumentParser(
        prog="web-search-agent",
        description=(
            "Ask a question; the agent searches the web (Brave or SearXNG) "
            "and answers with cited sources."
        ),
    )
    parser.add_argument(
        "question",
        nargs="*",
        help="The question to ask. If omitted, an interactive session starts.",
    )
    parser.add_argument(
        "-i",
        "--interactive",
        action="store_true",
        help="Start an interactive prompt loop (repeat questions until you quit).",
    )
    return parser


async def _answer(question: str, settings: Settings) -> None:
    """Run the agent for a single question and print the answer.

    Args:
        question (str): The question to research.
        settings (Settings): Pre-loaded settings to reuse across calls.
    """
    print("Searching…", flush=True)
    answer = await run_agent(question, settings=settings)
    print(f"\n{answer}\n")


async def _interactive(settings: Settings) -> None:
    """Run an interactive question/answer loop until the user exits.

    Args:
        settings (Settings): Pre-loaded settings to reuse across calls.
    """
    print("Web Search Agent — ask a question, or type 'exit' to quit.")
    while True:
        try:
            question = input("\n> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if question.lower() in {"exit", "quit"}:
            return
        if not question:
            continue
        await _answer(question, settings)


def main() -> None:
    """CLI entry point.

    Parses arguments, validates configuration, then either answers a single
    question or starts an interactive loop.
    """
    parser = build_parser()
    args = parser.parse_args()

    # Load and validate settings up front so config errors are reported clearly
    # before any LLM or network calls are attempted.
    try:
        settings = load_settings()
    except ValidationError as exc:
        parser.exit(
            2,
            f"Configuration error:\n{exc}\n\n"
            "Check your .env file against .env.example.\n",
        )

    question = " ".join(args.question).strip()

    if args.interactive or not question:
        asyncio.run(_interactive(settings))
    else:
        asyncio.run(_answer(question, settings))


if __name__ == "__main__":
    main()
