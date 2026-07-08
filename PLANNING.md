# PLANNING.md

## Project

**Web Search Agent** — a Pydantic AI agent that answers questions using live web
search results, backed by either the **Brave Search API** or a **SearXNG**
instance. The agent is also exposed as a **FastMCP** server so it can be used as
an MCP tool provider by clients such as Claude Desktop or Cursor.

## Goals

- Provide a single agent with one `search_web` tool.
- Support two interchangeable search backends (Brave and SearXNG). The backend
  is chosen automatically based on which credential is present in the
  environment — no code change required to switch.
- Work with any OpenAI-compatible LLM provider (OpenAI, OpenRouter, Ollama).
- Expose the capability over MCP via a FastMCP server.

## Architecture

```
first-ai-agent/
├── .env.example            # Template for required environment variables
├── requirements.txt        # Python dependencies
├── pytest.ini              # Pytest config (asyncio auto mode)
├── server.py               # FastMCP server exposing web_search + research tools
├── web_search_agent/
│   ├── __init__.py         # Public package exports
│   ├── agent.py            # Agent definition, model factory, run logic
│   ├── tools.py            # search_brave() + search_searxng() implementations
│   ├── prompts.py          # System prompt
│   └── settings.py         # Env-driven, validated settings (pydantic-settings)
└── tests/
    └── test_tools.py       # Unit tests for the search tool functions
```

### Key decisions

- **Backend selection**: `Settings` validates that exactly one of
  `BRAVE_API_KEY` / `SEARXNG_BASE_URL` is set. The agent's `search_web` tool
  dispatches to the matching function at runtime.
- **Model configuration**: OpenAI, OpenRouter and Ollama all speak the OpenAI
  API, so a single `OpenAIProvider(base_url=..., api_key=...)` handles all
  three. `LLM_BASE_URL`, `LLM_API_KEY` and `LLM_CHOICE` drive it.
- **Normalised results**: Both backends return a `list[SearchResult]`
  (`title`, `url`, `description`) so the agent is backend-agnostic.
- **Dependency injection**: Following the Pydantic AI weather-agent example, a
  shared `httpx.AsyncClient` and the search credentials are injected via a
  `SearchDeps` dataclass through `RunContext`.

## Style & Conventions

- Python, PEP8, type hints, `black` formatting.
- Google-style docstrings on every function.
- Files kept under 500 lines; code grouped by responsibility.
- `pydantic` for all data validation.

## Testing

- Pytest with `pytest-asyncio`.
- Tool functions tested in isolation using `httpx.MockTransport` (no network).
- Each function covered by expected-use, edge, and failure cases.
