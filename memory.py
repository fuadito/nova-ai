# memory.py
# Responsible for everything related to conversation history:
# storing messages, limiting how many we keep, and saving to disk.

import json                       # built-in module for reading and writing JSON files
import os
from datetime import datetime     # built-in class for working with dates and times
from pathlib import Path          # built-in class for working with file paths


class ConversationMemory:
    """Stores chat messages and the user's name, and saves them to a JSON file.

    Defaults are set in __init__ rather than as class attributes, so each
    instance gets its own values instead of sharing them.
    """

    def __init__(self, filepath: str | Path | None = None, max_turns: int = 50):
        # 'self' refers to the particular object being created.
        # Default: next to this file, so it doesn't depend on where Nova was started.
        # NOVA_HISTORY overrides it, which the tests use to avoid touching your real history.
        if filepath is None:
            filepath = os.environ.get("NOVA_HISTORY", Path(__file__).resolve().parent / "chat_history.json")
        self.filepath = Path(filepath)    # Path objects handle slashes on any OS
        self.max_turns = max_turns        # keep only this many messages in memory
        self.history, self.user_name = self._load()

    def _load(self) -> tuple[list, str | None]:
        """Read history and name from disk. The leading underscore marks this as internal."""
        if not self.filepath.exists():
            return [], None   # first run: nothing saved yet

        try:
            # 'with' opens the file and guarantees it is closed afterward, even if an error occurs.
            with self.filepath.open("r", encoding="utf-8") as f:
                data = json.load(f)   # turn JSON text into Python lists/dicts
        except json.JSONDecodeError:
            # 'try/except' catches errors so the program can recover instead of crashing.
            # Here the file exists but is not valid JSON.
            print("Warning: history file was damaged. Starting fresh.")
            return [], None

        # Old format: a plain list of messages with no name stored.
        if isinstance(data, list):
            return data, None

        # New format: a dictionary with "name" and "messages" keys.
        if isinstance(data, dict):
            messages = data.get("messages", [])   # [] if the key is missing
            name = data.get("name")               # None if the key is missing
            return messages, name

        # Valid JSON with an unexpected shape, such as a number or a string.
        return [], None

    def add(self, role: str, text: str) -> None:
        """Record one message. 'role' is either 'user' or 'bot'."""
        entry = {
            "role": role,
            "text": text,
            "time": datetime.now().isoformat(timespec="seconds"),
        }
        self.history.append(entry)   # add to the end of the list

        # Slicing keeps only the last max_turns items. A negative index counts
        # from the end of the list, so [-50:] means "the last 50 items."
        self.history = self.history[-self.max_turns:]

    def last(self, n: int = 5) -> list:
        """Return the last n messages, default 5."""
        return self.history[-n:]

    def save(self) -> None:
        """Write the name and the messages to the JSON file."""
        data = {"name": self.user_name, "messages": self.history}

        # Write to a temporary file, then swap it in. If the power is cut or the
        # computer shuts down mid-write, the old file stays intact instead of being half-written.
        temp = self.filepath.with_name(self.filepath.name + ".tmp")
        with temp.open("w", encoding="utf-8") as f:
            # indent=2 makes the file human-readable.
            # ensure_ascii=False keeps non-English characters readable.
            json.dump(data, f, indent=2, ensure_ascii=False)
        temp.replace(self.filepath)

    def clear(self) -> None:
        """Erase all messages, both in memory and on disk. The name is kept."""
        self.history = []
        self.save()   # overwrite the file with an empty message list