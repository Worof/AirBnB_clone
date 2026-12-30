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


def stream(services, messages, tools=None, longest=1200, timeout=60):
    """Asks the models in order until one answers.

    Yields pieces of text as they arrive, then the complete message as a
    dictionary with `content` and `tool_calls`.
    """
    failed = []
    for address, secret, model in [(a, s, m) for a, s, names in
                                   services or [] for m in names]:
        body = {"model": model, "messages": messages, "stream": True,
                "max_tokens": longest}
        usable = tools or []
        if address == GEMINI_URL:
            # Its thinking counts too, and it can't run the gateway's search.
            body.update(max_tokens=longest + 3000, reasoning_effort="low")
            usable = [t for t in usable if t is not WEB_SEARCH]
        if usable:
            body["tools"] = usable
        started = False
        try:
            for piece in _read(address, secret, body, timeout):
                started = started or isinstance(piece, str)
                yield piece
            return
        except (OSError, ValueError, KeyError) as error:
            detail = str(error)
            if isinstance(error, urllib.error.HTTPError):
                detail += " " + error.read(400).decode("utf-8", "replace")
            log.warning("Model %s failed: %s", model, detail)
            failed.append(model)
            if started:
                break
    raise AIError("no answer from " + (", ".join(failed) or "any model"))


def _read(address, secret, body, timeout):
    """Reads one model's answer from the event stream."""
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
    for piece in stream(services, [{"role": "system", "content": system},
                                 {"role": "user", "content": question}],
                        tools, longest):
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
