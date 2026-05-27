from typing import Literal

from openai import OpenAI

from config.settings import settings


def get_deepseek_client() -> OpenAI:
    return OpenAI(
        api_key=settings.deepseek_api_key,
        base_url=f"{settings.deepseek_base_url}/v1",
    )
