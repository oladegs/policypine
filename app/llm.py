from groq import Groq, GroqError, RateLimitError

from app.config import settings


class LLMError(Exception):
    """Something went wrong. The message is safe to show to the user."""


def ask_llm(instructions: str, prompt: str, schema: dict) -> str:
    """Send one request to the AI model and return its reply as JSON text."""
    try:
        client = Groq(api_key=settings.groq_api_key, timeout=30)
        response = client.chat.completions.create(
            model=settings.groq_model,
            messages=[
                {"role": "system", "content": instructions},
                {"role": "user", "content": prompt},
            ],
            temperature=0,
            max_completion_tokens=1500,
            response_format={
                "type": "json_schema",
                "json_schema": {"name": "reply", "strict": True, "schema": schema},
            },
        )
    except RateLimitError as error:
        raise LLMError("The free AI limit was reached. Please try again shortly.") from error
    except GroqError as error:
        print("AI request failed:", error)  # details for you, in the terminal
        raise LLMError("The AI service isn't available right now.") from error
    return response.choices[0].message.content or ""