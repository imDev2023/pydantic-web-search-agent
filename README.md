# Web Search Agent

A [Pydantic AI](https://ai.pydantic.dev/) agent that answers questions using
live web search results. It can search the web with **either** the
[Brave Search API](https://brave.com/search/api/) **or** a self-hosted
[SearXNG](https://docs.searxng.org/) instance — whichever you configure. The
agent is also exposed as a [FastMCP](https://gofastmcp.com/) server so it can be
plugged into any MCP client (Claude Desktop, Cursor, etc.).

## Features

- 🔎 **One tool, two backends** — `search_web` uses Brave or SearXNG depending on
  which credential is set. Switch backends by changing your `.env`, no code
  changes.
- 🧠 **Any OpenAI-compatible LLM** — works with OpenAI, OpenRouter, or a local
  Ollama server.
- 🔌 **MCP server** — a FastMCP server (`server.py`) exposes `web_search` and
  `research` tools to MCP clients.
- ✅ **Tested** — the search functions are covered by unit tests using mocked
  HTTP transport (no network required).

## Project structure

```
web_search_agent/
├── agent.py      # Agent definition, model factory, run logic
├── tools.py      # search_brave() + search_searxng()
├── prompts.py    # System prompt
├── settings.py   # Validated environment settings
├── cli.py        # Command-line interface (one-shot + interactive)
└── __main__.py   # `python -m web_search_agent` entry point
server.py         # FastMCP server
tests/            # Unit tests
```

## Setup

1. **Create a virtual environment and install dependencies:**

   ```bash
   python -m venv .venv
   source .venv/bin/activate        # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. **Configure your environment:**

   ```bash
   cp .env.example .env
   ```

   Then edit `.env`:

   | Variable            | Description                                                        |
   | ------------------- | ------------------------------------------------------------------ |
   | `LLM_PROVIDER`      | `openai`, `openrouter`, or `ollama`.                               |
   | `LLM_BASE_URL`      | Base URL of the OpenAI-compatible API.                            |
   | `LLM_API_KEY`       | API key for OpenAI/OpenRouter (leave as a placeholder for Ollama).|
   | `LLM_CHOICE`        | The model name, e.g. `gpt-4o-mini`.                               |
   | `BRAVE_API_KEY`     | Brave Search API key — **set this to use Brave**.                |
   | `SEARXNG_BASE_URL`  | SearXNG base URL — **set this to use SearXNG** instead.          |

   > **Set exactly one** of `BRAVE_API_KEY` or `SEARXNG_BASE_URL`. Startup fails
   > fast if neither (or both) is configured.

   ### Example: OpenAI + Brave

   ```env
   LLM_PROVIDER=openai
   LLM_BASE_URL=https://api.openai.com/v1
   LLM_API_KEY=sk-...
   LLM_CHOICE=gpt-4o-mini
   BRAVE_API_KEY=BSA...
   SEARXNG_BASE_URL=
   ```

   ### Example: Ollama + SearXNG (fully local)

   ```env
   LLM_PROVIDER=ollama
   LLM_BASE_URL=http://localhost:11434/v1
   LLM_API_KEY=ollama
   LLM_CHOICE=qwen2.5:7b
   BRAVE_API_KEY=
   SEARXNG_BASE_URL=http://localhost:8080
   ```

   > **SearXNG note:** your instance must have the JSON output format enabled in
   > `settings.yml` (`search.formats` must include `json`), otherwise the API
   > returns `403 Forbidden`.

## Usage

### Run the agent from the CLI

Ask a one-shot question:

```bash
python -m web_search_agent "What are the latest Pydantic AI releases?"
```

Or start an interactive session (ask repeatedly until you type `exit`):

```bash
python -m web_search_agent --interactive
# or just run it with no question:
python -m web_search_agent
```

`python -m web_search_agent.agent "..."` also works as an alias. See all options
with `python -m web_search_agent -h`.

Or use it from your own code:

```python
import asyncio
from web_search_agent import run_agent

answer = asyncio.run(run_agent("What are the latest Pydantic AI releases?"))
print(answer)
```

### Run the MCP server

The FastMCP server exposes two tools — `web_search` (structured results) and
`research` (full agent answer):

```bash
python server.py            # stdio transport
# or
fastmcp run server.py
```

Example MCP client (Claude Desktop) config entry:

```json
{
  "mcpServers": {
    "web-search-agent": {
      "command": "/path/to/.venv/bin/python",
      "args": ["/path/to/first-ai-agent/server.py"]
    }
  }
}
```

## Testing

```bash
pytest
```

## How backend selection works

`web_search_agent/settings.py` validates the environment at load time:

- If only `BRAVE_API_KEY` is set → the agent uses `search_brave`.
- If only `SEARXNG_BASE_URL` is set → the agent uses `search_searxng`.
- If neither or both are set → a clear validation error is raised.
