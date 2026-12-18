# list_voices.py
# Run this once to see which voices are installed, and their IDs for NOVA_VOICE.
#     python list_voices.py

import pyttsx3

engine = pyttsx3.init()
for voice in engine.getProperty("voices"):
    print(voice.id)
    print("  name:", voice.name)
    print("  languages:", voice.languages)
