import json
import os
import re
from typing import Any, Optional, Type, TypeVar

from dotenv import load_dotenv
from openai import OpenAI
from pydantic import BaseModel, ValidationError

_APP_ENV = os.path.abspath(os.path.join(os.path.dirname(__file__), ".env"))
load_dotenv(dotenv_path=_APP_ENV, override=True)

T = TypeVar("T", bound=BaseModel)

_JSON_FENCE_RE = re.compile(r"```(?:json)?\s*([\s\S]*?)\s*```", re.IGNORECASE)


def _extract_json_candidate(text: str) -> str:
    """
    Best-effort extraction of a JSON object/array from model output.
    Handles code fences and extra leading/trailing text.
    """
    m = _JSON_FENCE_RE.search(text)
    if m:
        return m.group(1).strip()

    # If the model added prose, try to grab the first JSON object/array.
    start_obj = text.find("{")
    start_arr = text.find("[")
    starts = [i for i in (start_obj, start_arr) if i != -1]
    if not starts:
        return text.strip()

    start = min(starts)
    end_obj = text.rfind("}")
    end_arr = text.rfind("]")
    end = max(end_obj, end_arr)
    if end != -1 and end > start:
        return text[start : end + 1].strip()

    return text.strip()


def _coerce_for_schema(data: Any, schema: Type[T]) -> Any:
    """
    Small coercions for common schema mismatches.
    - If schema expects {"articles": [...]} but model returns [...], wrap it.
    """
    try:
        fields = getattr(schema, "model_fields", {})  # pydantic v2
        if isinstance(data, list) and "articles" in fields:
            return {"articles": data}
    except Exception:
        pass
    return data


def get_client() -> OpenAI:
    """
    Returns an OpenAI SDK client configured for OpenAI-compatible providers
    (e.g. Groq, OpenRouter) via OPENAI_BASE_URL.
    """
    api_key = os.getenv("OPENAI_API_KEY")
    base_url = os.getenv("OPENAI_BASE_URL")

    default_headers = {}
    if os.getenv("OPENROUTER_SITE_URL"):
        default_headers["HTTP-Referer"] = os.getenv("OPENROUTER_SITE_URL")
    if os.getenv("OPENROUTER_APP_NAME"):
        default_headers["X-Title"] = os.getenv("OPENROUTER_APP_NAME")

    return OpenAI(
        api_key=api_key,
        base_url=base_url,
        default_headers=default_headers or None,
    )


def chat_parse_json(
    *,
    client: OpenAI,
    model: str,
    system_prompt: str,
    user_prompt: str,
    schema: Type[T],
    temperature: float = 0.7,
) -> Optional[T]:
    """
    Ask the model to return STRICT JSON matching `schema`, then parse with Pydantic.
    Works with providers that support /chat/completions but not /responses.
    """
    schema_name = schema.__name__
    format_instructions = (
        f"Return ONLY valid JSON for a single object matching the {schema_name} schema. "
        "No markdown, no code fences, no extra text. Ensure the JSON parses with json.loads()."
    )

    completion = client.chat.completions.create(
        model=model,
        temperature=temperature,
        messages=[
            {"role": "system", "content": system_prompt.strip()},
            {"role": "system", "content": format_instructions},
            {"role": "user", "content": user_prompt},
        ],
    )

    content = (completion.choices[0].message.content or "").strip()
    if not content:
        return None

    candidate = _extract_json_candidate(content)
    try:
        data = json.loads(candidate)
    except json.JSONDecodeError:
        # Some providers return slightly-invalid JSON; don't crash the pipeline.
        return None

    data = _coerce_for_schema(data, schema)

    try:
        return schema.model_validate(data)
    except ValidationError:
        return None

