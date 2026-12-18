# speech.py
# Records speech and turns it into text, fully offline.

import contextlib
import json
import os
import queue
from pathlib import Path

import sounddevice as sd
from vosk import KaldiRecognizer, Model

# %LOCALAPPDATA%\Nova\models by default, so it doesn't depend on where Nova
# was started from or on having write access next to the installed files.
MODEL_PATH = Path(os.environ.get(
    "NOVA_VOSK_MODEL",
    Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Nova" / "models" / "vosk-model-small-en-us-0.15"))

SAMPLE_RATE = 16000
BLOCK_SIZE = 8000
MIC_TIMEOUT = 3   # seconds without any audio before the microphone counts as dead


class MicrophoneError(Exception):
    """The microphone can't be opened, or it stopped delivering audio."""


@contextlib.contextmanager
def microphone():
    audio = queue.Queue()

    def callback(indata, frames, time, status):
        audio.put(bytes(indata))

    try:
        stream = sd.RawInputStream(
            samplerate=SAMPLE_RATE, blocksize=BLOCK_SIZE, dtype="int16", channels=1, callback=callback,
        )
        stream.start()
    except sd.PortAudioError as error:
        raise MicrophoneError(f"Can't open the microphone: {error}") from error

    try:
        yield audio
    finally:
        try:
            stream.stop()
            stream.close()
        except sd.PortAudioError:
            pass


def next_block(audio: queue.Queue) -> bytes:
    try:
        return audio.get(timeout=MIC_TIMEOUT)
    except queue.Empty:
        raise MicrophoneError("No audio from the microphone.") from None


def load_model() -> Model:
    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Speech model not found at {MODEL_PATH}. Download it into that folder, "
            "or set NOVA_VOSK_MODEL to where it is.")
    return Model(str(MODEL_PATH))


def listen(model: Model, words: list[str] | None = None, max_seconds: float = 8) -> str:
    if words:
        recognizer = KaldiRecognizer(model, SAMPLE_RATE, json.dumps(words + ["[unk]"]))
    else:
        recognizer = KaldiRecognizer(model, SAMPLE_RATE)

    max_blocks = int(max_seconds * SAMPLE_RATE / BLOCK_SIZE)

    with microphone() as audio:
        for _ in range(max_blocks):
            if recognizer.AcceptWaveform(next_block(audio)):
                text = json.loads(recognizer.Result())["text"]
                text = text.replace("[unk]", "").strip()
                if text:
                    return text

    return ""
