import time
import httpx
from pydantic import ValidationError
from google import genai
from google.genai import errors, types
from app.config import GEMINI_API_KEY, GEMINI_MODEL_ID, MAX_RETRIES, TIMEOUT_SECONDS
from app.schemas import ExtractionResult, UserInput
from datetime import date

SYSTEM_PROMPT = "\n".join([
    "You are an expense extraction assistant.",
    "Extract expenses from the technician's text and receipt images.",
    "One message may contain several expenses.",
    "Never guess an amount. If it is missing or unclear, return null.",
    "If an expense is mentioned without an amount, still return it with amount null.",
    "If an amount has no clear type, do not return it. Ask what it was for.",
    "If something is missing, ask one short question in Egyptian Arabic.",
])

def build_contents(user_input: UserInput, context: str | None = None) -> list:
    contents = [f"Today's date: {date.today().isoformat()}"]
    if context:
        contents.append(context)

    if user_input.text:
        contents.append(user_input.text)

    for image in user_input.images:
        mime_type = "image/png" if image.startswith(b"\x89PNG") else "image/jpeg"
        contents.append(types.Part.from_bytes(data=image, mime_type=mime_type))

    return contents

client = genai.Client(
    api_key=GEMINI_API_KEY,
    http_options=types.HttpOptions(timeout=TIMEOUT_SECONDS * 1000))


def call_model(user_input: UserInput, context: str | None = None) -> ExtractionResult:
    response = client.models.generate_content(
        model=GEMINI_MODEL_ID,
        contents=build_contents(user_input, context),
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            response_mime_type="application/json",
            response_schema=ExtractionResult,
        ),
    )
    return ExtractionResult.model_validate_json(response.text or "")


class LLMError(Exception):
    pass


def extract_expenses(user_input: UserInput, context: str | None = None) -> ExtractionResult:
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            return call_model(user_input, context)
        except errors.APIError as e:
            if e.code != 429 and e.code < 500:
                raise LLMError("The AI service rejected the request. Nothing was saved.") from e
            last_error = e
        except (httpx.TransportError, ValidationError) as e:
            last_error = e

        if attempt < MAX_RETRIES:
            time.sleep(2 ** (attempt - 1))

    raise LLMError("Could not process your message. Nothing was saved, please send it again.") from last_error