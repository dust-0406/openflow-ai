
from app.services.ai_service import get_ai_client, get_model


def summarize_text(text: str):
    if not text.strip():
        return {
            "summary": "No text provided",
            "length": 0,
        }

    client = get_ai_client()

    response = client.chat.completions.create(
        model=get_model(),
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
