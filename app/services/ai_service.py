
import os
import httpx
from dotenv import load_dotenv
from openai import OpenAI
from functools import lru_cache

load_dotenv()


@lru_cache(maxsize=1)
def get_ai_client():
    api_key = os.getenv("DEEPSEEK_API_KEY")
    base_url = os.getenv("DEEPSEEK_BASE_URL") or "https://api.deepseek.com"

    if not api_key:
        raise RuntimeError("DEEPSEEK_API_KEY is not configured.")

    proxy_client = httpx.Client(trust_env=False)

    client = OpenAI(
        api_key=api_key,
        base_url=base_url,
        http_client=proxy_client
    )

    return client


def get_model() -> str:
    return os.getenv("DEEPSEEK_MODEL") or "deepseek-chat"
