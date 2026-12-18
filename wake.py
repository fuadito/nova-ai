# wake.py
# Listens for the wake phrase "hey nova" and ignores everything else.

import json
import os

from vosk import KaldiRecognizer, Model

from speech import SAMPLE_RATE, microphone, next_block

WAKE_GREETING = "hey"
WAKE_NAME = "nova"
WAKE_PHRASE = f"{WAKE_GREETING} {WAKE_NAME}"
MIN_CONFIDENCE = float(os.environ.get("NOVA_WAKE_CONFIDENCE", "0.85"))
DEBUG_WAKE = False   # set True to print each word heard and its confidence


def _heard_wake_phrase(items: list[dict]) -> bool:
    for first, second in zip(items, items[1:]):
        if first["word"] == WAKE_GREETING and second["word"] == WAKE_NAME:
            confidence = min(first.get("conf", 0), second.get("conf", 0))
            if confidence >= MIN_CONFIDENCE:
                return True
    return False


def wait_for_wake_word(model: Model) -> None:
    """Block until the wake phrase is heard with enough confidence. Returns only then.

    Raises MicrophoneError if the microphone can't be opened or goes silent.
    """
    recognizer = KaldiRecognizer(model, SAMPLE_RATE, json.dumps([WAKE_PHRASE, "[unk]"]))
    recognizer.SetWords(True)

    with microphone() as audio:
        while True:
            if recognizer.AcceptWaveform(next_block(audio)):
                items = json.loads(recognizer.Result()).get("result", [])
                if DEBUG_WAKE:
                    for item in items:
                        print(f"Wake heard: {item['word']!r} confidence {item.get('conf', 0):.2f}")
                if _heard_wake_phrase(items):
                    return
