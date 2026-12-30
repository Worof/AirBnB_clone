"""Talks to language models.

Two services can do the work. With GEMINI_API_KEY set, Google's Gemini comes
first: its free plan needs no card. Vercel's AI Gateway is next. On Vercel
the project signs in to it by itself, but its free credit needs a card on the
account. Elsewhere it takes AI_GATEWAY_API_KEY.

GEMINI_MODELS and AI_MODELS can name other models, best one first.
"""
import json
import logging
import os
import queue
import threading
import time
import urllib.error
import urllib.request
from flask import has_request_context, request

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/openai/" \
    "chat/completions"
URL = os.environ.get(
    "AI_GATEWAY_URL", "https://ai-gateway.vercel.sh/v1/chat/completions")


def _names(setting, default):
    """Reads a list of models from the settings."""
    return [name.strip() for name in os.environ.get(
        setting, default).split(",") if name.strip()]


GEMINI_MODELS = _names("GEMINI_MODELS", "gemini-3.8-flash,gemini-3.6-flash,"
                                        "gemini-3.5-flash-lite")
MODELS = _names("AI_MODELS", "tencent/hy4.1-flash,alibaba/qwen4-35b-a3b")
# The gateway runs these searches itself and hands the model the results.
WEB_SEARCH = {"type": "vercel:parallel_search", "config": {"mode": "fast"}}
log = logging.getLogger(__name__)


# Seconds: before another model joins in, before giving up, and how long a
# model that was too busy or too slow is left alone.
WAIT, LIMIT, REST = 2.5, 25, 300
_resting = {}


class AIError(Exception):
    """Raised when no model gave an answer."""


def key():
    """Returns the services that can be used: where, key and models."""
    services = []
    if os.environ.get("GEMINI_API_KEY", "").strip():
        services.append((GEMINI_URL, os.environ["GEMINI_API_KEY"].strip(),
                         GEMINI_MODELS))
    token = has_request_context() and \
        request.headers.get("x-vercel-oidc-token") or \
        os.environ.get("AI_GATEWAY_API_KEY") or \
        os.environ.get("VERCEL_OIDC_TOKEN")
    if token:
        services.append((URL, token, MODELS))
    return services


def stream(services, messages, tools=None, longest=1200, quick=False):
    """Yields the answer of whichever model is first to give one.

    The models are asked in order. One that fails is followed by the next at
    once, and one that stays silent gets company after WAIT seconds. `quick`
    starts with the lightest model. Yields pieces of text as they arrive,
    then the complete message as a dictionary with `content` and
    `tool_calls`.
    """
    line_up = []
    for address, secret, names in services or []:
        for model in reversed(names) if quick else names:
            line_up.append((address, secret, model))
    # Models that were just too busy go last.
    line_up.sort(key=lambda one: _resting.get(one[2], 0) > time.monotonic())
    news, failed, asked, running = queue.Queue(), [], [], 0
    winner, began = None, time.monotonic()
    while True:
        if winner is None and len(asked) < len(line_up) and (
                not running or time.monotonic() - asked[-1] >= WAIT):
            threading.Thread(target=_ask_one, daemon=True, args=(
                news, len(asked), line_up[len(asked)], messages, tools,
                longest)).start()
            asked.append(time.monotonic())
            running += 1
        if not running or \
                winner is None and time.monotonic() - began > LIMIT:
            break
        try:
            number, piece = news.get(
                timeout=20 if winner is not None else 0.1)
        except queue.Empty:
            if winner is not None:
                break
            continue
        model = line_up[number][2]
        if isinstance(piece, Exception):
            running -= 1
            failed.append(model)
            if winner == number:
                break
        elif winner in (None, number):
            if winner is None:
                winner = number
                log.info("%s answered after %.1f s", model,
                         time.monotonic() - began)
                for late in range(number):
                    _resting.setdefault(line_up[late][2], 0)
                    _resting[line_up[late][2]] = time.monotonic() + REST
            if piece:
                yield piece
            if isinstance(piece, dict):
                return
    raise AIError("no answer from " + (", ".join(failed) or "any model"))


def _ask_one(news, number, one, messages, tools, longest):
    """Asks one model, on a thread of its own, and passes on its answer."""
    address, secret, model = one
    body = {"model": model, "messages": messages, "stream": True,
            "max_tokens": longest}
    usable = tools or []
    if address == GEMINI_URL:
        # Its thinking counts too, and it can't run the gateway's search.
        body.update(max_tokens=longest + 3000, reasoning_effort="low")
        usable = [t for t in usable if t is not WEB_SEARCH]
    if usable:
        body["tools"] = usable
    try:
        for piece in _read(address, secret, body, LIMIT):
            news.put((number, piece))
    except Exception as error:
        detail = str(error)
        if isinstance(error, urllib.error.HTTPError):
            detail += " " + error.read(400).decode("utf-8", "replace")
            if error.code in (403, 429, 503):
                _resting[model] = time.monotonic() + REST
        log.warning("Model %s failed: %s", model, " ".join(detail.split()))
        news.put((number, error))


def _read(address, secret, body, timeout):
    """Reads one model's answer from the event stream.

    Yields its text in pieces, empty ones while it prepares tool calls, and
    the complete message at the end.
    """
    call = urllib.request.Request(
        address, data=json.dumps(body).encode(), method="POST", headers={
            "Authorization": "Bearer " + secret,
            "Content-Type": "application/json"})
    content, calls = "", []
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
            for choice in event.get("choices") or []:
                delta = choice.get("delta") or {}
                if delta.get("content"):
                    content += delta["content"]
                    yield delta["content"]
                for part in delta.get("tool_calls") or []:
                    _add_part(calls, part)
                    yield ""
    if not content and not calls:
        raise ValueError("empty answer")
    for call in calls:
        call["id"] = call["id"] or "call_{}".format(calls.index(call))
        del call["index"]
    yield {"content": content, "tool_calls": calls}


def _add_part(calls, part):
    """Adds a piece of a tool call to the calls so far.

    Most services number the calls. Gemini may leave the number out or
    repeat it, so a new id also starts a new call. It signs its calls in
    `extra_content` and wants that back with the results.
    """
    index, function = part.get("index"), part.get("function") or {}
    same = [c for c in calls if c["index"] == index] if index is not None \
        else calls
    found = same[-1] if same else None
    other = found and part.get("id") and found["id"] and \
        part["id"] != found["id"]
    if not found or other or index is None and function.get("name"):
        found = {"index": index, "id": "", "name": "", "arguments": ""}
        calls.append(found)
    found["id"] = part.get("id") or found["id"]
    found["name"] = function.get("name") or found["name"]
    found["arguments"] += function.get("arguments") or ""
    if part.get("extra_content"):
        found["extra_content"] = part["extra_content"]


def ask(services, system, question, tools=None, longest=1200):
    """Asks one question and returns the text of the answer."""
    message = None
    messages = [{"role": "system", "content": system},
                {"role": "user", "content": question}]
    for piece in stream(services, messages, tools, longest):
        message = piece
    return message["content"]


def ask_json(services, system, question, tools=None, longest=2000):
    """Asks for a JSON object and returns it as a dictionary."""
    text = ask(services, system + "\nAnswer with one JSON object and nothing "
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
