"""Web search agent package.

A Pydantic AI agent that can search the web using either Brave or SearXNG.
"""

from .agent import SearchDeps, build_agent, get_model, run_agent
from .settings import Settings, load_settings
from .tools import SearchResult, search_brave, search_searxng

__all__ = [
    "SearchDeps",
    "SearchResult",
    "Settings",
    "build_agent",
    "get_model",
    "load_settings",
    "run_agent",
    "search_brave",
    "search_searxng",
]
