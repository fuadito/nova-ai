# test_assistant.py
# Tests for the shared logic: confirmation, notes-free command routing, and
# the local language model. These run on any OS, since they mock the actual
# Windows calls (covered separately in test_actions_windows.py).

import json
import os
import tempfile
import urllib.error
from pathlib import Path
from unittest import mock

# Isolate history before any Assistant is created, so tests never touch a real file.
os.environ["NOVA_HISTORY"] = str(Path(tempfile.mkdtemp()) / "history.json")
os.environ["NOVA_LLM"] = "off"   # tests that need the model switch it on and fake Ollama

import actions_windows as aw
import llm
from assistant import Assistant
from commander import clean_command


def _history_file() -> Path:
    path = Path(os.environ["NOVA_HISTORY"])
    path.unlink(missing_ok=True)
    return path


def test_filler_words_are_removed():
    assert clean_command("Open a chrome") == "open chrome"
    assert clean_command("please close the chrome") == "close chrome"


def test_dangerous_action_asks_first():
    _history_file()
    assistant = Assistant()
    reply = assistant.process("close chrome")
    assert "yes" in reply.lower()
    assert assistant.has_pending()


def test_no_cancels_a_pending_action():
    _history_file()
    assistant = Assistant()
    assistant.process("close chrome")
    assert assistant.process("no") == "Cancelled."
    assert not assistant.has_pending()


def test_confirmed_action_runs_after_yes():
    _history_file()
    assistant = Assistant()
    with mock.patch("actions_windows.subprocess.run") as fake_run:
        fake_run.return_value = mock.Mock(returncode=0, stderr="")
        assistant.process("close notepad")
        assistant.process("yes")
    assert fake_run.call_args.args[0] == aw.ACTIONS["close notepad"]["command"]


def test_safe_action_runs_at_once():
    _history_file()
    with mock.patch("actions_windows.is_running", return_value=False), \
         mock.patch("actions_windows.subprocess.Popen") as fake_popen:
        reply = Assistant().process("open notepad")
    assert fake_popen.call_args.args[0] == ["notepad.exe"]
    assert reply == "Opening Notepad."


def test_chat_still_works_for_unknown_commands():
    _history_file()
    with mock.patch("assistant.ask_model") as fake_ask:
        reply = Assistant().process("hello")
    assert isinstance(reply, str) and reply
    fake_ask.assert_not_called()


# ---- the local language model (Ollama is faked; nothing touches the network) ----

class _FakeResponse:
    def __init__(self, payload):
        self._bytes = json.dumps(payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def read(self):
        return self._bytes


def _fake_ollama(tags=("llama3.2:1b",), answer="Gravity pulls objects together.", sent=None):
    def urlopen(request, timeout=None):
        url = request.full_url
        if url.endswith("/api/tags"):
            return _FakeResponse({"models": [{"name": name} for name in tags]})
        if url.endswith("/api/chat"):
            if sent is not None:
                sent.append(json.loads(request.data))
            return _FakeResponse({"message": {"role": "assistant", "content": answer}})
        raise OSError("unexpected request: " + url)
    return urlopen


def _model_on(**fake_options):
    import contextlib
    stack = contextlib.ExitStack()
    stack.enter_context(mock.patch.object(llm, "ENABLED", True))
    stack.enter_context(mock.patch.object(llm, "MODEL_NAME", ""))
    stack.enter_context(mock.patch("llm.urllib.request.urlopen", _fake_ollama(**fake_options)))
    return stack


def test_unmatched_message_is_answered_by_the_model():
    _history_file()
    with mock.patch("assistant.ask_model", return_value="Gravity pulls things together.") as fake_ask:
        reply = Assistant().process("what is gravity")
    assert reply == "Gravity pulls things together."
    assert fake_ask.call_args.args[0] == "what is gravity"


def test_commands_never_reach_the_model():
    _history_file()
    with mock.patch("assistant.ask_model") as fake_ask, \
         mock.patch("actions_windows.subprocess.run") as fake_run, \
         mock.patch("actions_windows.is_running", return_value=False):
        fake_run.return_value = mock.Mock(returncode=0, stderr="")
        assistant = Assistant()
        for text in ("open notepad", "hello", "thanks", "close chrome", "no"):
            assistant.process(text)
    fake_ask.assert_not_called()


def test_model_failure_on_a_plain_message_uses_the_old_fallback():
    from knowledge import FALLBACK_RESPONSES
    _history_file()
    with mock.patch("assistant.ask_model", side_effect=llm.ModelError("down")):
        reply = Assistant().process("what is gravity")
    assert reply in FALLBACK_RESPONSES


def test_explicit_ask_never_runs_a_command():
    _history_file()
    with mock.patch("assistant.ask_model", return_value="Because.") as fake_ask, \
         mock.patch("actions_windows.subprocess.Popen") as fake_popen:
        assistant = Assistant()
        assert assistant.process("ask open chrome") == "Because."
    fake_popen.assert_not_called()
    assert fake_ask.call_args.args[0] == "open chrome"


def test_the_lock_is_free_while_the_model_thinks():
    _history_file()
    seen = []
    assistant = Assistant()

    def slow_model(question, context, user_name):
        seen.append(assistant.lock.locked())
        assistant.has_pending()   # would deadlock if the lock were held
        return "Done."

    with mock.patch("assistant.ask_model", slow_model):
        assistant.process("what is gravity")
    assert seen == [False]


def test_ask_model_sends_a_short_spoken_style_chat_request():
    sent = []
    with _model_on(sent=sent):
        reply = llm.ask_model("what is gravity", [], user_name="Alex")
    assert reply == "Gravity pulls objects together."
    request = sent[0]
    assert request["model"] == "llama3.2:1b"
    assert request["think"] is False
    assert "Alex" in request["messages"][0]["content"]


def test_ask_model_retries_without_think_when_the_model_rejects_it():
    def urlopen(request, timeout=None):
        url = request.full_url
        if url.endswith("/api/tags"):
            return _FakeResponse({"models": [{"name": "m"}]})
        body = json.loads(request.data)
        if "think" in body:
            raise urllib.error.HTTPError(url, 400, "no thinking", {}, None)
        return _FakeResponse({"message": {"role": "assistant", "content": "ok"}})

    with mock.patch.object(llm, "ENABLED", True), mock.patch.object(llm, "MODEL_NAME", ""), \
         mock.patch("llm.urllib.request.urlopen", urlopen):
        assert llm.ask_model("hi", []) == "ok"


def test_ask_model_explains_failures():
    with mock.patch.object(llm, "ENABLED", True), mock.patch.object(llm, "MODEL_NAME", ""):
        with mock.patch("llm.urllib.request.urlopen", side_effect=OSError("refused")):
            try:
                llm.ask_model("hi", [])
                raise AssertionError("expected ModelError")
            except llm.ModelError as error:
                assert "Is Ollama running" in str(error)


if __name__ == "__main__":
    tests = [fn for name, fn in sorted(globals().items()) if name.startswith("test_") and callable(fn)]
    for test in tests:
        test()
    print(f"All {len(tests)} assistant tests passed.")
