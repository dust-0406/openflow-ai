import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
# 改成DeepSeek的环境变量
api_key = os.getenv("DEEPSEEK_API_KEY")
if not api_key:
    raise RuntimeError(
        "DEEPSEEK_API_KEY is not configured."
    )

# DeepSeek base_url
client = OpenAI(
    api_key=api_key,
    base_url="https://api.deepseek.com"
)

def summarize_text(text: str):
    if not text.strip():
        return {
            "summary": "No text provided",
            "length": 0,
        }
    # DeepSeek 用 chat.completions，不是 responses.create（responses是OpenAI新接口，DS不支持）
    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a helpful text summarization assistant. "
                    "Summarize the user's text clearly and concisely."
                ),
            },
            {
                "role": "user",
                "content": text,
            },
        ],
    )
    return {
        "summary": response.choices[0].message.content,
        "length": len(text),
    }
