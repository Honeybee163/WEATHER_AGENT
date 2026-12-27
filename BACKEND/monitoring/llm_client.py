"""
One place for every LLM call of the agents.

For every call it writes a row to the agent call log (prompt, response,
latency, status). A failed call is also written to the failure log, with
the fallback that the agent uses instead. Callers get a result object
and never an exception, so an agent can always continue with its fallback.

Fallback chain of one call:
  1. the main model (GROQ_MODEL)
  2. the backup models (GROQ_FALLBACK_MODELS, another model of the same
     provider, so one model that is overloaded or retired does not matter)
  3. the agent's own template (rule-based text, no LLM)
A missing or wrong key skips the chain, as no model can answer then.
LLM_DISABLED=1 forces step 3.
"""

import os
import time
from dataclasses import dataclass
from typing import Any, Callable, Optional

from dotenv import load_dotenv

from monitoring import store

load_dotenv()

# Groq models change often, so the name can be set in .env
LLM_PROVIDER = "groq"
# `or`, not a default argument: a GitHub secret that does not exist becomes an
# EMPTY variable (not a missing one), and an empty model name makes every
# Groq call fail at once with a 400 error.
LLM_MODEL = (os.getenv("GROQ_MODEL") or "").strip() or "openai/gpt-oss-120b"

LLM_TIMEOUT_SECONDS = int(os.getenv("LLM_TIMEOUT_SECONDS") or "30")

# Backup models, tried one after the other when the main model fails
FALLBACK_MODELS = [
    name.strip()
    for name in (
        os.getenv("GROQ_FALLBACK_MODELS")
        or "openai/gpt-oss-20b,meta-llama/llama-4-scout-17b-16e-instruct,qwen/qwen3-32b"
    ).split(",")
    if name.strip()
]

MODEL_CHAIN = [LLM_MODEL] + [m for m in FALLBACK_MODELS if m != LLM_MODEL]

# One attempt for every model of the chain. A next attempt helps for rate
# limits, timeouts, overloaded models and a badly formatted answer. It does
# not help when the key is missing.
MAX_ATTEMPTS = int(os.getenv("LLM_MAX_ATTEMPTS") or len(MODEL_CHAIN))
RETRY_WAIT_SECONDS = 2

# Errors where a second try is useless
NO_RETRY = {"auth", "config"}


@dataclass
class LLMResult:

    ok: bool
    value: Any = None
    text: Optional[str] = None
    call_id: Optional[str] = None
    latency_seconds: float = 0.0
    attempts: int = 0
    model: Optional[str] = None
    error_type: Optional[str] = None
    error: Optional[str] = None


def make_client():

    if os.getenv("LLM_DISABLED") == "1":
        raise RuntimeError("GROQ_API_KEY is not set (LLM_DISABLED=1)")

    # Imported here so that a missing package also uses the fallback
    from groq import Groq

    api_key = os.getenv("GROQ_API_KEY", "").strip().strip("\"'")

    if not api_key:
        raise RuntimeError("GROQ_API_KEY is not set")

    return Groq(api_key=api_key, timeout=LLM_TIMEOUT_SECONDS)


def classify_error(error):

    name = type(error).__name__.lower()
    text = str(error).lower()

    if "GROQ_API_KEY is not set" in str(error):
        return "config"

    if isinstance(error, ImportError):
        return "config"

    if "validation" in name or isinstance(error, ValueError):
        return "validation"

    if "timeout" in name or "timed out" in text:
        return "timeout"

    if "ratelimit" in name or "rate limit" in text or "429" in text:
        return "rate_limit"

    if "authentication" in name or "permission" in name or "401" in text:
        return "auth"

    if "connection" in name:
        return "connection"

    if "internalserver" in name or "500" in text or "503" in text:
        return "server"

    return "error"


def format_prompt(messages):

    return "\n\n".join(
        f"[{message['role']}]\n{message['content']}" for message in messages
    )


# Reasoning models (gpt-oss, qwen3) spend part of max_completion_tokens on
# thinking. With a small budget the thinking uses it all and the answer is
# empty (finish_reason "length") or cut off in the middle of a report.
REASONING_MIN_TOKENS = int(os.getenv("LLM_REASONING_MIN_TOKENS") or "4000")

REASONING_EFFORT = (os.getenv("GROQ_REASONING_EFFORT") or "low").strip()

_AVAILABLE = None
_SKIP_LOGGED = False


def is_reasoning_model(model):

    return "gpt-oss" in model or "qwen3" in model


def request_settings(model, max_tokens):

    # (max_completion_tokens, extra_body) for one model
    if not is_reasoning_model(model):
        return max_tokens, None

    extra = {"reasoning_effort": REASONING_EFFORT} if "gpt-oss" in model else None

    return max(max_tokens, REASONING_MIN_TOKENS), extra


def available_models(client):

    # Model ids that this key can use (Groq lists them). An empty set means
    # "unknown": the chain is then used as it is.
    global _AVAILABLE

    if _AVAILABLE is None:

        try:
            _AVAILABLE = {item.id for item in client.models.list().data}

        except Exception:
            _AVAILABLE = set()

    return _AVAILABLE


def usable_chain():

    # Models of the chain that exist for this key. A retired or not
    # accessible model would only produce a 404 and waste an attempt.
    try:
        known = available_models(make_client())

    except Exception:
        return MODEL_CHAIN

    chain = [model for model in MODEL_CHAIN if not known or model in known]

    skipped = [model for model in MODEL_CHAIN if model not in chain]

    if skipped and chain:

        global _SKIP_LOGGED

        if not _SKIP_LOGGED:

            _SKIP_LOGGED = True

            store.log_fallback(
                "llm.models", "configured model chain",
                "skipped: " + ", ".join(skipped),
                "model not available for this API key"
            )

        return chain

    return MODEL_CHAIN


def call_llm(
    agent: str,
    messages: list,
    *,
    temperature: float = 0.3,
    max_tokens: int = 1500,
    validator: Optional[Callable[[str], Any]] = None,
    fallback: str = "template",
    max_attempts: int = MAX_ATTEMPTS,
    wait_seconds: float = RETRY_WAIT_SECONDS,
) -> LLMResult:

    # validator: gets the answer text, returns the usable value and raises
    # ValueError when the answer is not acceptable (for example a report
    # with an invented number). That counts as a failed call.
    last = LLMResult(ok=False)

    chain = usable_chain()

    max_attempts = min(max_attempts, len(chain)) if max_attempts else len(chain)

    for attempt in range(1, max_attempts + 1):

        # Attempt 1 = main model, then the backup models in order
        model = chain[min(attempt, len(chain)) - 1]

        call_id = store.new_id("call-")

        started = time.perf_counter()

        text, value, error, error_type = None, None, None, None

        try:
            client = make_client()

            budget, extra = request_settings(model, max_tokens)

            options = {"extra_body": extra} if extra else {}

            response = client.chat.completions.create(
                model=model,
                temperature=temperature,
                max_completion_tokens=budget,
                messages=messages,
                **options
            )

            text = response.choices[0].message.content

            if not text or not text.strip():

                reason = getattr(response.choices[0], "finish_reason", None)

                raise ValueError(
                    "LLM returned an empty answer"
                    + (f" (finish_reason={reason})" if reason else "")
                )

            value = validator(text) if validator else text

        except Exception as caught:

            error = f"{type(caught).__name__}: {caught}"
            error_type = classify_error(caught)

        latency = time.perf_counter() - started

        store.append("agent_call_log", {
            "call_id": call_id,
            "call_time": store.now_utc(),
            "agent": agent,
            "provider": LLM_PROVIDER,
            "model": model,
            "attempt": attempt,
            "prompt": format_prompt(messages),
            "response": text or "",
            "latency_seconds": round(latency, 3),
            "status": "success" if error is None else "failed",
            "error": error or "",
        })

        if error is None:

            return LLMResult(
                ok=True,
                value=value,
                text=text,
                call_id=call_id,
                latency_seconds=latency,
                attempts=attempt,
                model=model
            )

        last_try = attempt == max_attempts or error_type in NO_RETRY

        next_model = chain[min(attempt + 1, len(chain)) - 1]

        store.append("llm_failure_log", {
            "failure_id": store.new_id("fail-"),
            "failure_time": store.now_utc(),
            "call_id": call_id,
            "agent": agent,
            "model": model,
            "error_type": error_type,
            "error": error,
            "latency_seconds": round(latency, 3),
            # What happens after this failure
            "fallback": fallback if last_try else f"retry with {next_model}",
        })

        last = LLMResult(
            ok=False,
            text=text,
            call_id=call_id,
            latency_seconds=latency,
            attempts=attempt,
            model=model,
            error_type=error_type,
            error=error
        )

        if error_type in NO_RETRY:
            break

        if attempt < max_attempts:
            time.sleep(wait_seconds)

    return last