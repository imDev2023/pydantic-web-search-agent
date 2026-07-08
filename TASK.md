# TASK.md

## Active

_None._

## Completed

### 2026-07-08 — Documentation: troubleshooting section

- [x] Add a Troubleshooting section to `README.md` covering common config,
      Brave, SearXNG, and LLM (OpenAI/OpenRouter/Ollama) errors.

### 2026-07-08 — Command-line interface

- [x] Add `web_search_agent/cli.py` — argparse CLI supporting a one-shot
      question and an `--interactive` loop, with a friendly message on
      configuration errors.
- [x] Add `web_search_agent/__main__.py` so `python -m web_search_agent` runs
      the CLI; `python -m web_search_agent.agent` delegates to it too.
- [x] Update `README.md` usage section for the CLI.

### 2026-07-08 — Initial web search agent + MCP server

- [x] Research Brave Search API and SearXNG JSON API.
- [x] Research Pydantic AI agent/tool/dependency-injection patterns
      (weather-agent example).
- [x] Create `.env.example` with LLM + Brave/SearXNG variables.
- [x] Implement `web_search_agent/tools.py`:
  - [x] `search_brave()` — Brave Web Search API.
  - [x] `search_searxng()` — SearXNG JSON API.
  - [x] `SearchResult` normalised result model.
- [x] Implement `web_search_agent/settings.py` — validated env settings that
      require exactly one search backend.
- [x] Implement `web_search_agent/prompts.py` — system prompt.
- [x] Implement `web_search_agent/agent.py` — agent, model factory
      (OpenAI/OpenRouter/Ollama), and the dispatching `search_web` tool.
- [x] Build the FastMCP server `server.py` exposing `web_search` and `research`
      tools.
- [x] Write unit tests (`tests/test_tools.py`) for both search functions
      (expected / edge / failure cases). **7 tests passing.**
- [x] Write `PLANNING.md`, `README.md`, and this `TASK.md`.

## Discovered During Work

- SearXNG returns `403 Forbidden` when the JSON output format is disabled in
  `settings.yml`; documented this requirement in the README.
- Brave caps the `count` parameter at 20; `search_brave` clamps to this.

## Backlog / TODO

- [ ] Add an integration test that runs the agent against a mocked LLM
      (e.g. Pydantic AI `TestModel`).
- [ ] Support pagination / `offset` for Brave to fetch more than 20 results.
- [ ] Add optional result caching to reduce duplicate searches.
- [ ] Expose `max_results` and search backend as MCP server configuration.
