from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}

    # LLM provider: "deepseek" or "anthropic"
    llm_provider: str = "deepseek"

    # Anthropic (Claude)
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-4-6"

    # DeepSeek
    deepseek_api_key: str = ""
    deepseek_model: str = "deepseek-chat"
    deepseek_base_url: str = "https://api.deepseek.com"

    # Scoring weights
    weight_technical: float = 0.40
    weight_fundamental: float = 0.35
    weight_sentiment: float = 0.25

    # Cache TTL in hours
    cache_ttl_hours: int = 4
    technical_lookback_days: int = 250


settings = Settings()
