# notes.py
# Saves and reads short notes in a plain text file, one note per line.

import os 
from datetime import datetime
from pathlib import Path

PROJECT = Path(__file__).resolve().parent
NOTES_PATH = Path(os.environ.get("NOVA_NOTES", PROJECT / "notes.txt"))

NOTE_START = "take a note"   # the phrase that starts dictation by voice
READ_COUNT = 3 # how many of the latest notes to speak


def note_text(raw: str) -> str | None:
    """Return the note content if the text is a note request, otherwise None.

    Uses the raw text, not the cleaned command, so words like 'the' and 'a'
    are kept in the note. Returns "" when the request has no content yet.
    """
    text = raw.strip()
    lowered = text.lower()
    if lowered == NOTE_START:
        return ""
    for prefix in ("take a note ", "note "):
        if lowered.startswith(prefix):
            return text[len(prefix):].strip()
    return None


def save_note(content: str) -> str:
    """Append one note with its time, and return a sentence for the user."""
    if not content:
        return "What should the note say?"
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    try:
        with NOTES_PATH.open("a", encoding="utf-8") as f:
            f.write(f"{stamp}\t{content}\n")
    except OSError:
        return "I couldn't save the note."
    return "Note saved."

def read_notes() -> str:
    """Describe how many notes exist and speak the latest few."""
    if not NOTES_PATH.exists():
        return "You have no notes yet."
    lines = [line for line in NOTES_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not lines:
        return "You have no notes yet."
    recent = lines[-READ_COUNT:]
    # Each line is "time<TAB>text", so split once and keep the text part.
    spoken = "; ".join(line.split("\t", 1)[-1] for line in recent)
    return f"You have {len(lines)} notes. The latest {len(recent)}: {spoken}."