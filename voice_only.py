# voice_only.py
# Runs the voice assistant with no keyboard, for starting automatically at login.
#
# Started at login there is no console window, so anything Nova prints would
# be lost, including the error that explains why it didn't start. Everything
# is written to nova.log next to this file instead.

import sys
import time
from pathlib import Path

LOG_PATH = Path(__file__).resolve().parent / "nova.log"

if not (sys.stdout and sys.stdout.isatty()):
    sys.stdout = sys.stderr = LOG_PATH.open("a", encoding="utf-8", buffering=1)
    print(f"\n--- Nova voice-only started {time.strftime('%Y-%m-%d %H:%M:%S')} ---")

from assistant import Assistant
from speech import load_model
from voice_loop import start_voice

assistant = None
try:
    assistant = Assistant()
    model = load_model()
    start_voice(assistant, model)
    print("Voice assistant is running.")
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    pass
finally:
    if assistant is not None:
        assistant.save()
