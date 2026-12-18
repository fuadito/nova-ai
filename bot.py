# bot.py
# The "brain": understands user input and generates responses.
# This file knows nothing about files, history, or the screen,
# which makes it easy to test.

import random   # built-in module for random choices
import re       # built-in module for regular expressions (text patterns)

from knowledge import INTENTS, FALLBACK_RESPONSES   # import named items from knowledge.py


def normalize(text: str) -> str:
    """Prepare text for matching: lowercase it, remove punctuation, and tidy whitespace."""
    text = text.lower()   # convert to lowercase

    # re.sub(pattern, replacement, string) replaces every match of the pattern.
    # [^a-z0-9\s] matches any character that is NOT a lowercase letter, digit,
    # or whitespace. Each one becomes a single space.
    text = re.sub(r"[^a-z0-9\s]", " ", text)

    # split() breaks the text into words, ignoring any amount of whitespace.
    # join() puts the words back together with exactly one space between them.
    return " ".join(text.split())


def find_intent(user_text: str) -> str | None:
    """Return the name of the first intent whose keyword appears in the text.

    Returns None if no intent matches. 'str | None' means the return value
    is either a string or None.
    """
    # Wrapping the text in spaces makes matching whole words easier.
    # For example, "hi" won't match inside "this".
    padded = f" {normalize(user_text)} "

    for intent_name, data in INTENTS.items():    # the intent name and its data
        for keyword in data["keywords"]:         # nested loop over the keywords
            if f" {keyword} " in padded:         # whole-word substring check
                return intent_name               # first match wins

    return None   # no intent matched


class ChatBot:
    """A chatbot that replies to messages and remembers the user's name."""

    def __init__(self, name: str = "Nova"):
        self.name = name
        self.user_name = None   # set when the user introduces themselves

    def _learn_name(self, text: str) -> bool:
        """If the text says 'my name is X', remember X and return True. Otherwise return False."""
        # (\w+) captures one or more letters, digits, or underscores after "my name is".
        # re.IGNORECASE makes the match case-insensitive, so "My Name Is Alice" also matches.
        match = re.search(r"my name is (\w+)", text, re.IGNORECASE)

        if match:
            # group(1) is the captured name. capitalize() makes it "Alice" from "alice".
            self.user_name = match.group(1).capitalize()
            return True
        return False

    def reset_name(self) -> None:
        """Forget the user's name."""
        self.user_name = None

    def reply_known(self, user_text: str) -> str | None:
        """Reply from the built-in knowledge, or None if nothing in it matches."""
        # Step 1: special case. Learning a name takes priority.
        if self._learn_name(user_text):
            return f"Nice to meet you, {self.user_name}!"

        # Step 2: find an intent that matches the user's text.
        intent = find_intent(user_text)

        # Step 3: nothing matched, so the caller decides what to do (ask the model, or fall back).
        if intent is None:
            return None

        # Step 4: personalize when we can.
        if intent == "greeting" and self.user_name:
            return f"Hello, {self.user_name}! How can I help you today?"

        return random.choice(INTENTS[intent]["responses"])

    def fallback(self) -> str:
        """A reply for when nothing matched and there is no language model to ask."""
        return random.choice(FALLBACK_RESPONSES)

    def reply(self, user_text: str) -> str:
        """Produce a response to one message, using only the built-in knowledge."""
        return self.reply_known(user_text) or self.fallback()