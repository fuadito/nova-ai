# speak.py
# Speaks replies offline, using Windows' own SAPI5 voices through pyttsx3.
# No download needed: SAPI5 ships with Windows. Pick a different installed
# voice with NOVA_VOICE (run list_voices.py to see what's available).

import os

import pyttsx3

VOICE_ID = os.environ.get("NOVA_VOICE")   # None means: use the system default voice
RATE = int(os.environ.get("NOVA_SPEECH_RATE", "175"))   # words per minute, pyttsx3's default

_engine = None   # created once; pyttsx3 engines are not meant to be recreated per call


def _get_engine():
    global _engine
    if _engine is None:
        _engine = pyttsx3.init()
        _engine.setProperty("rate", RATE)
        if VOICE_ID:
            _engine.setProperty("voice", VOICE_ID)
    return _engine


def say(text: str) -> None:
    """Speak the text aloud. Prints it if the speech engine can't start."""
    try:
        engine = _get_engine()
        engine.say(text)
        engine.runAndWait()
    except Exception as error:   # pyttsx3 wraps a COM object; failures vary
        print(f"[voice unavailable: {error}] {text}")
