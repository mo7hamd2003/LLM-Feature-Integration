from dotenv import load_dotenv
from src.llm.prompt import load_system_prompt

import time
import json
import os
import openai
import logging
import random
from pathlib import Path

def get_llm_logger() -> logging.Logger:
    log_dir = Path(__file__).resolve().parents[2] / "logs"
    log_dir.mkdir(exist_ok=True)

    logger = logging.getLogger("llm_calls")
    logger.setLevel(logging.INFO)
    logger.propagate = False 

    if not logger.handlers:  
        handler = logging.FileHandler(log_dir / "llm_calls.jsonl")
        handler.setFormatter(logging.Formatter("%(message)s"))
        logger.addHandler(handler)

    return logger

logger = get_llm_logger()

PROMPT_VERSION = "job-v1"

load_dotenv()

client = openai.OpenAI(
    base_url= os.getenv("LLM_BASE_URL"),
    api_key= os.getenv("LLM_API_KEY"),
)

def extract_repair_after(exc) -> float | None:
    """Pull Retry from a 429 response if the server sent done."""
    response = getattr(exc, "response", None)
    if response is None:
        return None
    header = response.headers.get("retry-after")
    return float(header) if header else None

def call_with_backoff(fn, *args, max_attempts: int = 3, **kwargs):
    delays = [1, 2, 4]
    for attempt in range(max_attempts):
       try:
          return fn(*args, **kwargs)
       except (openai.BadRequestError, openai.AuthenticationError, openai.PermissionDeniedError):
          raise
       except openai.RateLimitError as e:
           if attempt == max_attempts - 1:
               raise
           retry_after = extract_repair_after(e)
           delay = retry_after if retry_after is not None else delays[attempt] + random.uniform(0, 0.5) 
           time.sleep(delay)
       except (openai.APITimeoutError, openai.InternalServerError, openai.APIConnectionError) as e:
           if attempt == max_attempts - 1:
               raise
           time.sleep(delays[attempt] + random.uniform(0, 0.5))
    raise RuntimeError("retry loop exhausted without returning or raising, this should be unreachable")

def timed_llm_call(diff: str, extra_messages: list | None = None, is_repair: bool = False) -> str:
    messages = [
        {"role": "system", "content": load_system_prompt()},
        {"role": "user", "content": json.dumps({"diff": diff})},
    ]
    if extra_messages:
        messages.extend(extra_messages)

    start = time.perf_counter()
    response = call_with_backoff(
        client.chat.completions.create,
        model=os.getenv("LLM_MODEL"),
        temperature=0.2,
        messages=messages,
    )
    duration_ms = round((time.perf_counter() - start) * 1000, 1)

    usage = response.usage
    logger.info(json.dumps({
        "timestamp": time.time(),
        "prompt_version": PROMPT_VERSION,
        "model": os.getenv("LLM_MODEL"),
        "input_tokens": usage.prompt_tokens if usage else None,
        "output_tokens": usage.completion_tokens if usage else None,
        "duration_ms": duration_ms,
        "is_repair": is_repair,
    }))

    return response.choices[0].message.content

