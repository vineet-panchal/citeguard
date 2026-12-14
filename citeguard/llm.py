"""Model calls with retries and an on-disk cache, so a rerun of the benchmark costs nothing and gives the
same answers. Model specs: `anthropic:<model>` (needs ANTHROPIC_API_KEY) or `fake:<name>` for tests."""
from __future__ import annotations

import hashlib
import json
import os
import random
import threading
import time

CACHE_DIR = os.environ.get("CITEGUARD_CACHE", os.path.join(os.path.dirname(__file__), "..", "results", "cache"))
_lock = threading.Lock()
_client = None
USAGE = {"calls": 0, "cached": 0, "in": 0, "out": 0, "truncated": 0}


def _load_env():
    path = os.path.join(os.path.dirname(__file__), "..", ".env")
    if os.path.exists(path):
        for line in open(path):
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.strip().split("=", 1)
                if v and k not in os.environ:
                    os.environ[k] = v


# Claude 5.5 models think by default, and thinking tokens count against max_tokens. CiteGuard's checks are
# short classification calls, so thinking is switched off: Haiku 5.5 accepts {"type": "disabled"}; Sonnet 5.5
# rejects that but "between_tools" turns off up-front thinking at its default effort (and this call has no tools).
THINKING = {"claude-haiku-5-5": {"type": "disabled"}, "claude-sonnet-5-5": {"type": "between_tools"}}
CONFIG_VERSION = "no-thinking-v2"


def _key(spec: str, system: str, user: str, max_tokens: int, temperature: float, sample: int) -> str:
    h = hashlib.sha256(json.dumps([CONFIG_VERSION, spec, system, user, max_tokens, sample]).encode()).hexdigest()
    return h


def _cache_path(h: str) -> str:
    return os.path.join(CACHE_DIR, h[:2], h + ".json")


def complete(spec: str, system: str, user: str, max_tokens: int = 600, temperature: float = 0.0,
             sample: int = 0) -> dict:
    """Return {"text", "in", "out", "cached"}."""
    if spec.startswith("fake:"):
        from .fakes import fake_complete
        return {"text": fake_complete(spec, system, user), "in": 0, "out": 0, "cached": False}
    h = _key(spec, system, user, max_tokens, temperature, sample)
    p = _cache_path(h)
    if os.path.exists(p):
        r = json.load(open(p))
        with _lock:
            USAGE["cached"] += 1
        r["cached"] = True
        return r
    provider, model = spec.split(":", 1)
    if provider != "anthropic":
        raise ValueError(f"unsupported provider {provider}")
    global _client
    with _lock:
        if _client is None:
            _load_env()
            import anthropic
            _client = anthropic.Anthropic()
    for i in range(8):
        try:
            kw = {"thinking": THINKING[model]} if model in THINKING else {}
            resp = _client.messages.create(model=model, max_tokens=max_tokens, system=system,
                                           messages=[{"role": "user", "content": user}], **kw)
            break
        except Exception as e:  # rate limits, overloads, transient network errors
            msg = str(e).lower()
            if i == 7 or not any(k in msg for k in ("rate", "429", "overload", "529", "timeout", "connection",
                                                       "500", "502", "503", "temporar")):
                raise
            time.sleep(min(60, 2 ** i + random.random()))
    text = "".join(b.text for b in resp.content if b.type == "text")
    r = {"text": text, "in": resp.usage.input_tokens, "out": resp.usage.output_tokens, "stop": resp.stop_reason}
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as fh:
        json.dump(r, fh)
    with _lock:
        USAGE["calls"] += 1
        USAGE["in"] += r["in"]
        USAGE["out"] += r["out"]
        USAGE["truncated"] += r["stop"] == "max_tokens"
    r["cached"] = False
    return r


def parse_json(text: str) -> dict | None:
    """Return the last JSON object in the reply. Models occasionally answer, then add a 'Correction:' with a second
    object; the later one is the model's final answer."""
    dec = json.JSONDecoder()
    found = None
    i = text.find("{")
    while i >= 0:
        try:
            obj, end = dec.raw_decode(text, i)
            if isinstance(obj, dict):
                found = obj
            i = text.find("{", end)
        except json.JSONDecodeError:
            i = text.find("{", i + 1)
    return found
