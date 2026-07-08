"""Unit tests for the web search tool functions.

These tests exercise :func:`search_brave` and :func:`search_searxng` in
isolation using an ``httpx.MockTransport`` so no real network calls are made.
Each function is covered by an expected-use, an edge case and a failure case.
"""

from __future__ import annotations

import httpx
import pytest

from web_search_agent.tools import (
    BRAVE_MAX_COUNT,
    SearchResult,
    search_brave,
    search_searxng,
)


def _client(handler) -> httpx.AsyncClient:
    """Build an httpx AsyncClient backed by a mock transport.

    Args:
        handler (Callable): A function taking an ``httpx.Request`` and returning
            an ``httpx.Response``.

    Returns:
        httpx.AsyncClient: A client whose requests are served by ``handler``.
    """
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


# --------------------------------------------------------------------------- #
# Brave
# --------------------------------------------------------------------------- #


@pytest.mark.asyncio
async def test_search_brave_expected_use() -> None:
    """Brave returns normalised SearchResult objects for a typical response."""

    def handler(request: httpx.Request) -> httpx.Response:
        # Verify auth header and query params are wired correctly.
        assert request.headers["X-Subscription-Token"] == "test-key"
        assert request.url.params["q"] == "pydantic ai"
        return httpx.Response(
            200,
            json={
                "web": {
                    "results": [
                        {
                            "title": "Pydantic AI",
                            "url": "https://ai.pydantic.dev",
                            "description": "Agent framework.",
                        }
                    ]
                }
            },
        )

    async with _client(handler) as client:
        results = await search_brave(client, "test-key", "pydantic ai")

    assert results == [
        SearchResult(
            title="Pydantic AI",
            url="https://ai.pydantic.dev",
            description="Agent framework.",
        )
    ]


@pytest.mark.asyncio
async def test_search_brave_edge_no_web_key() -> None:
    """Brave response without a `web` block yields an empty result list."""

    def handler(request: httpx.Request) -> httpx.Response:
        # `count` should be clamped to Brave's maximum of 20.
        assert int(request.url.params["count"]) == BRAVE_MAX_COUNT
        return httpx.Response(200, json={"query": {"original": "x"}})

    async with _client(handler) as client:
        results = await search_brave(client, "test-key", "x", count=100)

    assert results == []


@pytest.mark.asyncio
async def test_search_brave_failure_http_error() -> None:
    """A non-2xx Brave response raises HTTPStatusError."""

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"error": "unauthorized"})

    async with _client(handler) as client:
        with pytest.raises(httpx.HTTPStatusError):
            await search_brave(client, "bad-key", "x")


# --------------------------------------------------------------------------- #
# SearXNG
# --------------------------------------------------------------------------- #


@pytest.mark.asyncio
async def test_search_searxng_expected_use() -> None:
    """SearXNG returns normalised SearchResult objects for a typical response."""

    def handler(request: httpx.Request) -> httpx.Response:
        # Trailing slash on the base URL must not produce a double slash.
        assert str(request.url).startswith("http://localhost:8080/search")
        assert request.url.params["format"] == "json"
        return httpx.Response(
            200,
            json={
                "results": [
                    {
                        "title": "SearXNG",
                        "url": "https://searxng.org",
                        "content": "Privacy-respecting metasearch.",
                    }
                ]
            },
        )

    async with _client(handler) as client:
        results = await search_searxng(client, "http://localhost:8080/", "searxng")

    assert results == [
        SearchResult(
            title="SearXNG",
            url="https://searxng.org",
            description="Privacy-respecting metasearch.",
        )
    ]


@pytest.mark.asyncio
async def test_search_searxng_edge_empty_results() -> None:
    """SearXNG response with no results yields an empty list."""

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"results": []})

    async with _client(handler) as client:
        results = await search_searxng(client, "http://localhost:8080", "obscure")

    assert results == []


@pytest.mark.asyncio
async def test_search_searxng_failure_forbidden() -> None:
    """A 403 (JSON format disabled) raises HTTPStatusError."""

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(403, text="Forbidden")

    async with _client(handler) as client:
        with pytest.raises(httpx.HTTPStatusError):
            await search_searxng(client, "http://localhost:8080", "x")


@pytest.mark.asyncio
async def test_search_searxng_respects_max_results() -> None:
    """SearXNG results are truncated to the requested count."""

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "results": [
                    {"title": f"r{i}", "url": f"https://e/{i}", "content": "c"}
                    for i in range(10)
                ]
            },
        )

    async with _client(handler) as client:
        results = await search_searxng(client, "http://localhost:8080", "x", count=3)

    assert len(results) == 3
