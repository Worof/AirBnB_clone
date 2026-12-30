"""Talks to language models through Vercel's AI Gateway.

On Vercel the project signs in by itself, so there is no key to keep.
Elsewhere, set AI_GATEWAY_API_KEY. AI_MODELS can name other models, best
one first.
"""
import json
import logging
import os
import urllib.error
import urllib.request
from flask import has_request_context, request

URL = os.environ.get(
    "AI_GATEWAY_URL", "https://ai-gateway.vercel.sh/v1/chat/completions")
MODELS = [m.strip() for m in os.environ.get(
    "AI_MODELS",
    "tencent/hy4.1-flash,alibaba/qwen4-35b-a3b").split(",") if m.strip()]
# The gateway runs these searches itself and hands the model the results.
WEB_SEARCH = {"type": "vercel:parallel_search", "config": {"mode": "fast"}}
log = logging.getLogger(__name__)


class AIError(Exception):
    """Raised when no model gave an answer."""


def key():
    """Returns what to sign in with, or None."""
    if has_request_context():
        token = request.headers.get("x-vercel-oidc-token")
        if token:
            return token
    return os.environ.get("AI_GATEWAY_API_KEY") or \
        os.environ.get("VERCEL_OIDC_TOKEN")


def stream(secret, messages, tools=None, longest=1200, timeout=60):
    """Asks the models in order until one answers.

    Yields pieces of text as they arrive, then the complete message as a
    dictionary with `content` and `tool_calls`.
    """
    if not secret:
        raise AIError("not set up")
    reasons = []
    for model in MODELS:
        body = {"model": model, "messages": messages, "stream": True,
                "max_tokens": longest}
        if tools:
            body["tools"] = tools
        started = False
        try:
            for piece in _read(secret, body, timeout):
                started = started or isinstance(piece, str)
                yield piece
            return
        except (OSError, ValueError, KeyError) as error:
            detail = str(error)
            if isinstance(error, urllib.error.HTTPError):
                detail += " " + error.read(400).decode("utf-8", "replace")
            log.warning("Model %s failed: %s", model, detail)
            reasons.append(model)
            if started:
                break
    raise AIError("no answer from " + ", ".join(reasons))


def _read(secret, body, timeout):
    """Reads one model's answer from the event stream."""
    call = urllib.request.Request(
        URL, data=json.dumps(body).encode(), method="POST", headers={
            "Authorization": "Bearer " + secret,
            "Content-Type": "application/json"})
    content, calls = "", {}
    with urllib.request.urlopen(call, timeout=timeout) as answer:
        for raw in answer:
            line = raw.decode("utf-8", "replace").strip()
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            event = json.loads(data)
            if event.get("error"):
                raise ValueError(str(event["error"])[:300])
            for choice in event.get("choices", []):
                delta = choice.get("delta") or {}
                if delta.get("content"):
                    content += delta["content"]
                    yield delta["content"]
                for part in delta.get("tool_calls") or []:
                    found = calls.setdefault(part.get("index", 0), {
                        "id": "", "name": "", "arguments": ""})
                    function = part.get("function") or {}
                    found["id"] = part.get("id") or found["id"]
                    found["name"] = function.get("name") or found["name"]
                    found["arguments"] += function.get("arguments") or ""
    if not content and not calls:
        raise ValueError("empty answer")
    yield {"content": content, "tool_calls": [calls[i] for i in
                                              sorted(calls)]}


def ask(secret, system, question, tools=None, longest=1200):
    """Asks one question and returns the text of the answer."""
    message = None
    for piece in stream(secret, [{"role": "system", "content": system},
                                 {"role": "user", "content": question}],
                        tools, longest):
        message = piece
    return message["content"]


def ask_json(secret, system, question, tools=None, longest=2000):
    """Asks for a JSON object and returns it as a dictionary."""
    text = ask(secret, system + "\nAnswer with one JSON object and nothing "
               "else.", question, tools, longest)
    try:
        found = json.loads(text[text.index("{"):text.rindex("}") + 1])
    except ValueError as error:
        raise AIError("the answer wasn't JSON") from error
    if not isinstance(found, dict):
        raise AIError("the answer wasn't an object")
    return found


def line(**event):
    """Writes one event for the page: a line of JSON."""
    return json.dumps(event, ensure_ascii=False, default=str) + "\n"
