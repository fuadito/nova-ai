# assistant.py
# Holds the chatbot, memory, and commander. Keyboard and voice both use this object.

import threading
from collections.abc import Callable

from bot import ChatBot
from commander import Commander
from llm import ModelError, ask_model, question_text
from memory import ConversationMemory


class Assistant:
    """The shared state. Only one thread may use it at a time, guarded by a lock."""

    def __init__(self):
        self.memory = ConversationMemory()
        self.bot = ChatBot()
        self.bot.user_name = self.memory.user_name
        self.commander = Commander()
        self.lock = threading.Lock()

    def process(self, text: str, on_thinking: Callable[[], None] | None = None) -> str:
        """Handle one message and return the reply. Commands, and built-in chat
        are answered at once. Anything else is an open question for the local
        language model, which can take seconds, so on_thinking (if given) is
        called first, for example to say "One moment."
        """
        question = None
        explicit = False
        reply = None

        with self.lock:
            self.memory.add("user", text)

            if self.commander.pending is None:
                question = question_text(text)
                explicit = question is not None

            if question is None:
                reply = self.commander.handle(text)
                if reply is None:
                    reply = self.bot.reply_known(text)
                    if reply is None:
                        question = text

            context = list(self.memory.history[-7:-1])
            user_name = self.bot.user_name

        if reply is None:
            reply = self._answer_with_model(question, context, user_name, explicit, on_thinking)

        with self.lock:
            self.memory.add("bot", reply)
            self.memory.user_name = self.bot.user_name
            try:
                self.memory.save()
            except OSError as error:
                print(f"Error saving history: {error}")
            return reply

    def _answer_with_model(self, question, context, user_name, explicit, on_thinking) -> str:
        if explicit and not question:
            return "What would you like to ask?"
        if on_thinking:
            on_thinking()
        try:
            return ask_model(question, context, user_name)
        except ModelError as error:
            return str(error) if explicit else self.bot.fallback()

    def save(self) -> None:
        with self.lock:
            self.memory.save()

    def has_pending(self) -> bool:
        with self.lock:
            return self.commander.pending is not None

    def cancel_pending(self) -> bool:
        with self.lock:
            had_pending = self.commander.pending is not None
            self.commander.pending = None
            return had_pending