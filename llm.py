# llm.py
# An optional local language model for open-ended questions, through Ollama.
# Nova works without it: if Ollama isn't running, the old replies are used.
#
# The model only produces a sentence to speak. Its output is never passed to the
# command handler, so it cannot run anything on the computer.

import json
import os
import re
import urllib.error
import urllib.request

OLLAMA_URL = os.environ.get("NOVA_OLLAMA_URL", "http://127.0.0.1:11434")
MODEL_NAME = os.environ.get("NOVA_MODEL", "")
ENABLED = os.environ.get("NOVA_LLM", "on").lower() not in ("off", "0", "no", "false")

KEEP_ALIVE = os.environ.get("NOVA_KEEP_ALIVE", "2m")
TIMEOUT_SECONDS = 60
MAX_TOKENS = 150
MAX_REPLY_CHARS = 350
HISTORY_TURNS = 6

ASK_START = "ask a question"

SYSTEM_PROMPT = (
    "You are Nova, a friendly voice assistant on the user's Windows computer. "
    "Your answers are read aloud, so reply in one to three short, plain sentences. "
    "Never use lists, markdown, emoji or code blocks. "
    "You have no internet access and no live information such as weather, news, prices or "
    "sports scores, so say so if asked. "
    "If you are not sure of an answer, say you are not sure instead of guessing. "
    "You cannot control the computer yourself. If the user wants an action, tell them to ask "
    "Nova with a command such as 'open chrome' or 'open notepad'."
)


class ModelError(Exception):
    """The language model can't answer. The message says why, in words fit to speak."""


def question_text(raw: str) -> str | None:
    text = raw.strip()
    lowered = text.lower()
    if lowered in ("ask", ASK_START):
        return ""
    if lowered.startswith("ask "):
        content = text[4:].strip()
        return "" if content.lower() in ("a question", "question") else content
    return None


def clean_reply(text: str) -> str:
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
    text = re.sub(r"^\s*(?:[-•*]|\d+[.)])\s+", "", text, flags=re.MULTILINE)
    text = re.sub(r"[*`#]+", "", text)
    text = " ".join(text.split())
    if len(text) > MAX_REPLY_CHARS:
        cut = text[:MAX_REPLY_CHARS]
        end = max(cut.rfind(". "), cut.rfind("! "), cut.rfind("? "))
        text = cut[:end + 1] if end > 0 else cut.rstrip() + "..."
    return text


def _request(path: str, payload: dict | None = None) -> dict:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = urllib.request.Request(
        f"{OLLAMA_URL}{path}", data=data,
        headers={"Content-Type": "application/json"},
        method="POST" if data is not None else "GET",
    )
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        return json.loads(response.read().decode("utf-8"))


def pick_model() -> str:
    if MODEL_NAME:
        return MODEL_NAME
    names = [m["name"] for m in _request("/api/tags").get("models", []) if "embed" not in m["name"]]
    if not names:
        raise ModelError("No language model is installed. Install one with ollama pull.")
    return names[0]


def ask_model(question: str, history: list[dict], user_name: str | None = None) -> str:
    if not ENABLED:
        raise ModelError("The language model is turned off.")

    system = SYSTEM_PROMPT + (f" The user's name is {user_name}." if user_name else "")
    messages = [{"role": "system", "content": system}]
    for entry in history[-HISTORY_TURNS:]:
        role = "user" if entry["role"] == "user" else "assistant"
        messages.append({"role": role, "content": entry["text"]})
    messages.append({"role": "user", "content": question})

    try:
        payload = {
            "model": pick_model(),
            "messages": messages,
            "stream": False,
            "think": False,
            "keep_alive": KEEP_ALIVE,
            "options": {"num_predict": MAX_TOKENS},
        }
        try:
            answer = _request("/api/chat", payload)
        except urllib.error.HTTPError as error:
            if error.code != 400:
                raise
            del payload["think"]
            answer = _request("/api/chat", payload)
        reply = clean_reply(answer["message"]["content"])
    except ModelError:
        raise
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise ModelError("I can't reach the language model. Is Ollama running?") from error

    if not reply:
        raise ModelError("The language model gave an empty answer.")
    return reply