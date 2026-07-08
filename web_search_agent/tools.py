"""Web search tool functions.

This module holds the two low-level search implementations used by the agent:

- :func:`search_brave` queries the Brave Web Search API.
- :func:`search_searxng` queries a SearXNG instance.

Both functions are provider-agnostic in their return type: they normalise the
provider-specific JSON into a list of :class:`SearchResult` objects so the agent
does not need to know which backend produced them.
"""

from __future__ import annotations

from httpx import AsyncClient
from pydantic import BaseModel

# Brave's public Web Search API endpoint.
BRAVE_SEARCH_URL = "https://api.search.brave.com/res/v1/web/search"

# Brave caps `count` at 20 results per request.
BRAVE_MAX_COUNT = 20


class SearchResult(BaseModel):
    """A single normalised web search result.

    Attributes:
        title (str): The title of the result page.
        url (str): The URL of the result page.
        description (str): A short snippet describing the page contents.
    """

    title: str
    url: str
    description: str


async def search_brave(
    client: AsyncClient,
    api_key: str,
    query: str,
    count: int = 10,
) -> list[SearchResult]:
    """Search the web using the Brave Web Search API.

    Args:
        client (AsyncClient): An open httpx async client used for the request.
        api_key (str): The Brave Search API subscription token.
        query (str): The search query.
        count (int): Maximum number of results to return (capped at 20 by Brave).

    Returns:
        list[SearchResult]: The normalised web results.

    Raises:
        httpx.HTTPStatusError: If Brave returns a non-2xx response.
    """
    # Reason: Brave rejects requests where `count` exceeds 20, so clamp it.
    count = max(1, min(count, BRAVE_MAX_COUNT))

    response = await client.get(
        BRAVE_SEARCH_URL,
        params={"q": query, "count": count},
        headers={
            "Accept": "application/json",
            "X-Subscription-Token": api_key,
        },
    )
    response.raise_for_status()
    data = response.json()

    # The web results live under the optional `web.results` array. A query that
    # matches no web pages (e.g. only news/videos) omits `web` entirely.
    results = data.get("web", {}).get("results", [])
    return [
        SearchResult(
            title=item.get("title", ""),
            url=item.get("url", ""),
            description=item.get("description", ""),
        )
        for item in results[:count]
    ]


async def search_searxng(
    client: AsyncClient,
    base_url: str,
    query: str,
    count: int = 10,
) -> list[SearchResult]:
    """Search the web using a SearXNG instance.

    Args:
        client (AsyncClient): An open httpx async client used for the request.
        base_url (str): The base URL of the SearXNG instance
            (e.g. ``http://localhost:8080``).
        query (str): The search query.
        count (int): Maximum number of results to return.

    Returns:
        list[SearchResult]: The normalised web results.

    Raises:
        httpx.HTTPStatusError: If SearXNG returns a non-2xx response. Note that
            instances with the JSON format disabled return ``403 Forbidden``.
    """
    # Reason: `base_url` may be provided with or without a trailing slash; strip
    # it so we always build a well-formed `/search` endpoint.
    endpoint = f"{base_url.rstrip('/')}/search"

    response = await client.get(
        endpoint,
        params={
            "q": query,
            "format": "json",
            "categories": "general",
        },
    )
    response.raise_for_status()
    data = response.json()

    # SearXNG returns a flat, relevance-ordered `results` array.
    results = data.get("results", [])
    return [
        SearchResult(
            title=item.get("title", ""),
            url=item.get("url", ""),
            description=item.get("content", ""),
        )
        for item in results[:count]
    ]
