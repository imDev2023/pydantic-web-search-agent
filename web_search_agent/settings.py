"""Environment-driven configuration for the web search agent.

Loads and validates settings from a ``.env`` file (or the process environment)
using pydantic-settings. See ``.env.example`` for the full list of variables.
"""

from __future__ import annotations

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Validated application settings loaded from the environment.

    Attributes:
        llm_provider (str): One of ``openai``, ``openrouter`` or ``ollama``.
        llm_base_url (str): Base URL for the OpenAI-compatible API.
        llm_api_key (str): API key for the LLM provider (ignored by Ollama).
        llm_choice (str): The model name to use for the agent.
        brave_api_key (str | None): Brave Search API key, if using Brave.
        searxng_base_url (str | None): SearXNG base URL, if using SearXNG.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    llm_provider: str = Field(default="openai")
    llm_base_url: str = Field(default="https://api.openai.com/v1")
    # Reason: Ollama accepts any non-empty key, so we default to a placeholder
    # rather than forcing the user to set one.
    llm_api_key: str = Field(default="ollama")
    llm_choice: str = Field(default="gpt-4o-mini")

    brave_api_key: str | None = Field(default=None)
    searxng_base_url: str | None = Field(default=None)

    @model_validator(mode="after")
    def _check_search_provider(self) -> "Settings":
        """Ensure exactly one web search provider is configured.

        Returns:
            Settings: The validated settings instance.

        Raises:
            ValueError: If neither or both search providers are configured.
        """
        brave = bool(self.brave_api_key)
        searxng = bool(self.searxng_base_url)
        if not brave and not searxng:
            raise ValueError(
                "No web search provider configured: set either BRAVE_API_KEY "
                "or SEARXNG_BASE_URL in your environment."
            )
        if brave and searxng:
            raise ValueError(
                "Both BRAVE_API_KEY and SEARXNG_BASE_URL are set; configure "
                "only one so the agent knows which search backend to use."
            )
        return self


def load_settings() -> Settings:
    """Load and validate settings from the environment.

    Returns:
        Settings: The validated settings instance.
    """
    return Settings()
