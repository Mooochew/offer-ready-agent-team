"""The one thin wrapper for OpenAI structured-output calls.

With OFFER_READY_FAKE_MODELS=1 it makes no network call and returns the canned output in
tests/fixtures/model_outputs/<task>.json (or OFFER_READY_FAKE_OUTPUTS/<task>.json).
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Callable

import common


class ModelError(RuntimeError):
    pass


def fake_outputs_dir() -> Path:
    override = os.environ.get("OFFER_READY_FAKE_OUTPUTS")
    if override:
        return Path(override)
    return common.code_root() / "tests" / "fixtures" / "model_outputs"


def structured_call(
    task: str,
    system_prompt: str,
    user_prompt: str,
    schema: dict,
    model_env: str = "FACTS_MODEL",
    temperature: float | None = 0,
) -> dict:
    """Return the parsed JSON object the model produced for `schema`."""
    common.load_env()

    if common.fake_models_enabled():
        canned = fake_outputs_dir() / f"{task}.json"
        if not canned.exists():
            raise ModelError(f"fake models on, but no canned output at {canned}")
        return json.loads(canned.read_text(encoding="utf-8"))

    model = os.environ.get(model_env)
    if not model:
        raise ModelError(f"{model_env} is not set; add it to .env")
    if not os.environ.get("OPENAI_API_KEY"):
        raise ModelError("OPENAI_API_KEY is not set; add it to .env")

    from openai import OpenAI

    client = OpenAI()
    request = {
        "model": model,
        "input": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "text": {
            "format": {
                "type": "json_schema",
                "name": task.replace("-", "_"),
                "schema": schema,
                "strict": True,
            }
        },
    }
    if temperature is not None:
        request["temperature"] = temperature

    try:
        response = client.responses.create(**request)
    except Exception as error:  # some reasoning models reject temperature; retry once without it
        if temperature is not None and "temperature" in str(error):
            request.pop("temperature")
            response = client.responses.create(**request)
        else:
            raise ModelError(f"OpenAI call failed: {error}") from error

    try:
        return json.loads(response.output_text)
    except (json.JSONDecodeError, AttributeError) as error:
        raise ModelError(f"model did not return valid JSON: {error}") from error


def text_call(
    task: str,
    prompt: str,
    model_env: str,
    fake: Callable[[], str] | None = None,
    temperature: float | None = None,
) -> str:
    """One plain-text call (a single user message). Fake mode returns fake() or <task>.txt."""
    common.load_env()

    if common.fake_models_enabled():
        if fake:
            return fake()
        canned = fake_outputs_dir() / f"{task}.txt"
        if not canned.exists():
            raise ModelError(f"fake models on, but no canned output at {canned}")
        return canned.read_text(encoding="utf-8")

    model = os.environ.get(model_env)
    if not model:
        raise ModelError(f"{model_env} is not set; add it to .env")
    if not os.environ.get("OPENAI_API_KEY"):
        raise ModelError("OPENAI_API_KEY is not set; add it to .env")

    from openai import OpenAI

    request = {"model": model, "input": [{"role": "user", "content": prompt}]}
    if temperature is not None:
        request["temperature"] = temperature

    client = OpenAI()
    try:
        response = client.responses.create(**request)
    except Exception as error:  # some reasoning models reject temperature; retry once without it
        if temperature is not None and "temperature" in str(error):
            request.pop("temperature")
            response = client.responses.create(**request)
        else:
            raise ModelError(f"OpenAI call failed: {error}") from error
    return response.output_text
