# commander.py
# Decides whether the text is a laptop command, handles yes/no confirmation,
# and routes note requests to the notes file.

import re

from actions_windows import ACTIONS, run_action
from notes import note_text, save_note

# Words people say naturally that don't change what a command means.
FILLER_WORDS = {"a", "an", "the", "my", "please"}


def clean_command(text: str) -> str:
    """Lowercase the text, remove punctuation and filler words.

    'Open a browser.' becomes 'open browser', so spoken and typed input match.
    """
    text = text.lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)   # remove punctuation
    words = text.split()
    return " ".join(word for word in words if word not in FILLER_WORDS)


class Commander:
    """Routes text to actions and remembers a command waiting for confirmation."""

    def __init__(self):
        # None means nothing is waiting. A string means "waiting for yes or no".
        self.pending = None

    def handle(self, text: str) -> str | None:
        """Return a reply if the input was a command or note, or None for ordinary chat."""
        cleaned = clean_command(text)

        # Case 1: we already asked a question, so this text is the answer.
        if self.pending is not None:
            action, self.pending = self.pending, None   # clear the waiting state
            if cleaned == "yes":
                return run_action(action)
            return "Cancelled."   # any answer other than "yes" cancels

        # Case 2: a note. Uses the raw text, so words like "the" are kept.
        content = note_text(text)
        if content is not None:
            return save_note(content)

        # Case 3: not a command at all. Let the chatbot handle it.
        if cleaned not in ACTIONS:
            return None

        # Case 4: a dangerous command. Ask first and remember the request.
        if ACTIONS[cleaned]["confirm"]:
            self.pending = cleaned
            return f"Are you sure you want to {cleaned}? Say yes to continue."

        # Case 5: a safe command. Run it now.
        return run_action(cleaned)