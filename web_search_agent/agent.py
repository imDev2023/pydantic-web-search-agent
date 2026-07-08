"""Main web search agent definition and execution logic.

Defines a Pydantic AI agent whose single tool searches the web using either
Brave or SearXNG, depending on which credential is present in the environment.
The agent talks to any OpenAI-compatible LLM (OpenAI, OpenRouter or Ollama)
configured through the ``LLM_*`` environment variables.
"""

from __future__ import annotations

from dataclasses import dataclass

from httpx import AsyncClient
from pydantic_ai import Agent, ModelRetry, RunContext
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider

from .prompts import SYSTEM_PROMPT
from .settings import Settings, load_settings
from .tools import SearchResult, search_brave, search_searxng


@dataclass
class SearchDeps:
    """Runtime dependencies injected into the agent.

    Attributes:
        client (AsyncClient): Shared httpx async client for outbound requests.
        brave_api_key (str | None): Brave Search API key, if configured.
        searxng_base_url (str | None): SearXNG base URL, if configured.
    """

    client: AsyncClient
    brave_api_key: str | None = None
    searxng_base_url: str | None = None


def get_model(settings: Settings) -> OpenAIChatModel:
    """Build the OpenAI-compatible model from settings.

    OpenAI, OpenRouter and Ollama all speak the OpenAI API, so a single
    ``OpenAIProvider`` configured with a ``base_url`` and ``api_key`` covers all
    three providers.

    Args:
        settings (Settings): The validated application settings.

    Returns:
        OpenAIChatModel: The configured model for the agent.
    """
    provider = OpenAIProvider(
        base_url=settings.llm_base_url,
        api_key=settings.llm_api_key,
    )
    return OpenAIChatModel(settings.llm_choice, provider=provider)


# The agent is created lazily via `build_agent` so that importing this module
# never requires a fully configured environment (helpful for tests and tooling).
def build_agent(settings: Settings | None = None) -> Agent[SearchDeps, str]:
    """Construct the web search agent.

    Args:
        settings (Settings | None): Settings to configure the model with. When
            omitted, settings are loaded from the environment.

    Returns:
        Agent[SearchDeps, str]: The configured agent.
    """
    settings = settings or load_settings()
    agent: Agent[SearchDeps, str] = Agent(
        get_model(settings),
        deps_type=SearchDeps,
        instructions=SYSTEM_PROMPT,
        retries=2,
    )

    @agent.tool
    async def search_web(
        ctx: RunContext[SearchDeps],
        query: str,
        max_results: int = 10,
    ) -> list[SearchResult]:
        """Search the web and return a list of results.

        The backend (Brave or SearXNG) is chosen automatically based on which
        credential was supplied in the environment.

        Args:
            query (str): The search query.
            max_results (int): Maximum number of results to return.

        Returns:
            list[SearchResult]: The web results (title, url, description).
        """
        if ctx.deps.brave_api_key:
            return await search_brave(
                ctx.deps.client, ctx.deps.brave_api_key, query, max_results
            )
        if ctx.deps.searxng_base_url:
            return await search_searxng(
                ctx.deps.client, ctx.deps.searxng_base_url, query, max_results
            )
        # Reason: Surface a retryable error to the model rather than crashing;
        # this should never happen because Settings validates the config.
        raise ModelRetry(
            "No web search provider is configured. Set BRAVE_API_KEY or "
            "SEARXNG_BASE_URL."
        )

    return agent


async def run_agent(question: str, settings: Settings | None = None) -> str:
    """Run the agent against a single question and return its answer.

    Args:
        question (str): The user's question.
        settings (Settings | None): Optional pre-loaded settings.

    Returns:
        str: The agent's final natural-language answer.
    """
    settings = settings or load_settings()
    agent = build_agent(settings)
    async with AsyncClient() as client:
        deps = SearchDeps(
            client=client,
            brave_api_key=settings.brave_api_key,
            searxng_base_url=settings.searxng_base_url,
        )
        result = await agent.run(question, deps=deps)
        return result.output


if __name__ == "__main__":
    # Delegate to the CLI so `python -m web_search_agent.agent "question"` works.
    from .cli import main

    main()
