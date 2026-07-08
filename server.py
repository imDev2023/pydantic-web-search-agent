"""FastMCP server exposing the web search agent over the Model Context Protocol.

Provides two tools to MCP clients (e.g. Claude Desktop, Cursor):

- ``web_search``: a direct web search returning structured results.
- ``research``: runs the full Pydantic AI agent, which searches the web and
  synthesises a natural-language answer.

The active search backend (Brave or SearXNG) is selected automatically based on
which credential is set in the environment. Run with ``python server.py`` (stdio
transport) or ``fastmcp run server.py``.
"""

from __future__ import annotations

from fastmcp import FastMCP
from httpx import AsyncClient

from web_search_agent.agent import run_agent
from web_search_agent.settings import load_settings
from web_search_agent.tools import search_brave, search_searxng

mcp: FastMCP = FastMCP(
    name="web-search-agent",
    instructions=(
        "Tools for searching the web (via Brave or SearXNG) and for running a "
        "research agent that answers questions using live web results."
    ),
)


@mcp.tool
async def web_search(query: str, max_results: int = 10) -> list[dict]:
    """Search the web and return structured results.

    Uses Brave or SearXNG depending on which credential is configured.

    Args:
        query (str): The search query.
        max_results (int): Maximum number of results to return.

    Returns:
        list[dict]: Results, each with ``title``, ``url`` and ``description``.
    """
    settings = load_settings()
    async with AsyncClient() as client:
        if settings.brave_api_key:
            results = await search_brave(
                client, settings.brave_api_key, query, max_results
            )
        else:
            results = await search_searxng(
                client, settings.searxng_base_url, query, max_results
            )
    return [result.model_dump() for result in results]


@mcp.tool
async def research(question: str) -> str:
    """Answer a question by running the web search agent end-to-end.

    The agent decides when to search the web, reads the results, and returns a
    synthesised, source-cited answer.

    Args:
        question (str): The question to research.

    Returns:
        str: The agent's natural-language answer.
    """
    return await run_agent(question)


if __name__ == "__main__":
    # Default stdio transport, suitable for local MCP clients.
    mcp.run()
