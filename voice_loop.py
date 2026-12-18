# voice_loop.py
# Runs in a background thread: wake phrase, then a spoken conversation.

import threading
import time

from actions_windows import ACTIONS
from knowledge import INTENTS
from llm import ASK_START
from notes import NOTE_START
from speak import say
from speech import MicrophoneError, listen
from wake import WAKE_PHRASE, wait_for_wake_word

FIRST_COMMAND_SECONDS = 8    # time to speak after the wake phrase
FOLLOW_UP_SECONDS = 6        # time to speak between replies before the conversation ends
NOTE_SECONDS = 12            # time to dictate a note
NAME_SECONDS = 6             # time to say a name
QUESTION_SECONDS = 10        # time to ask an open question
NAME_START = "my name is"    # the phrase that starts introducing yourself by voice
RETRY_SECONDS = 5            # wait before trying again after a microphone or other failure
# Goodbye phrases come from knowledge.py, so chat and voice share one list.
GOODBYE_PHRASES = INTENTS["goodbye"]["keywords"]


def voice_vocabulary() -> list[str]:
    """Every phrase the voice path should recognize: commands, yes/no, notes, names, questions, and chat keywords."""
    phrases = list(ACTIONS) + ["yes", "no", NOTE_START, NAME_START, ASK_START]
    for data in INTENTS.values():
        phrases += data["keywords"]
    return sorted(set(phrases))


VOICE_VOCAB = voice_vocabulary()


def is_goodbye(text: str) -> bool:
    """True if the text contains a goodbye phrase as whole words."""
    padded = f" {text.lower()} "
    return any(f" {phrase} " in padded for phrase in GOODBYE_PHRASES)


def wake_reply(assistant) -> str:
    """The spoken reply after the wake phrase. Uses the user's name when it's known."""
    name = assistant.bot.user_name
    return f"Yes, {name}?" if name else "Yes?"


def _dictate(model, text: str) -> str:
    """Handle phrases that need a second, open-listening step: notes, names and questions.

    The command list can't contain every note, name or question, so after 'take a note',
    'my name is' or 'ask a question' Nova asks for the rest and listens with no word list.
    Any other text is returned unchanged.
    """
    phrase = text.strip().lower()   # strip() removes spaces at the ends, lower() ignores capitals

    if phrase == NOTE_START:
        say("What's the note?")
        content = listen(model, max_seconds=NOTE_SECONDS)
        if not content:
            say("I didn't catch the note.")
            return ""
        return f"{NOTE_START} {content}"

    if phrase == NAME_START:
        say("What's your name?")
        content = listen(model, max_seconds=NAME_SECONDS)
        if not content:
            say("I didn't catch your name.")
            return ""
        return f"{NAME_START} {content}"

    if phrase == ASK_START:
        say("What's your question?")
        content = listen(model, max_seconds=QUESTION_SECONDS)
        if not content:
            say("I didn't catch the question.")
            return ""
        return f"ask {content}"   # the "ask" prefix sends it to the model, never to the command list

    return text


def hold_conversation(assistant, model) -> None:
    """Talk with the user after the wake phrase, until the conversation ends."""
    say(wake_reply(assistant))

    text = listen(model, words=VOICE_VOCAB, max_seconds=FIRST_COMMAND_SECONDS)
    text = _dictate(model, text)

    # The conversation continues while the user keeps speaking.
    while text:
        if is_goodbye(text):
            say("Okay, talk later.")
            break

        reply = assistant.process(text, on_thinking=lambda: say("One moment."))
        print(f"\n{assistant.bot.name} (voice): {reply}")
        say(reply)

        # After a dangerous action is requested, only "yes" or "no" is accepted.
        words = ["yes", "no"] if assistant.has_pending() else VOICE_VOCAB
        text = listen(model, words=words, max_seconds=FOLLOW_UP_SECONDS)
        text = _dictate(model, text)

    # Silence during a confirmation counts as "no".
    if assistant.cancel_pending():
        say("Cancelled, I didn't hear an answer.")


def voice_loop(assistant, model) -> None:
    """Wait for the wake phrase, then hold a conversation, again and again.

    If the microphone fails, say so once and keep retrying, so unplugging and
    replugging a headset doesn't leave Nova deaf. Any other unexpected error
    is reported the same way, because an error that escapes this function ends
    the background thread and Nova would silently stop listening.
    """
    say(f"Ready. Say {WAKE_PHRASE} to talk to me.")
    problem_reported = False   # set before the loop, so the first failure can't hit an unset name

    while True:
        try:
            wait_for_wake_word(model)
            problem_reported = False
            hold_conversation(assistant, model)

        except MicrophoneError as error:
            assistant.cancel_pending()   # a half-finished confirmation must not linger
            print(f"Microphone problem: {error}")
            if not problem_reported:
                say("I can't hear the microphone. I'll keep trying.")
                problem_reported = True
            time.sleep(RETRY_SECONDS)

        except Exception as error:   # keeps the thread alive
            assistant.cancel_pending()
            print(f"Voice error: {error!r}")
            if not problem_reported:
                say("Something went wrong, but I'm still listening.")
                problem_reported = True
            time.sleep(RETRY_SECONDS)


def start_voice(assistant, model) -> None:
    """Start the voice loop in a background thread."""
    # daemon=True means the thread stops automatically when the main program exits.
    thread = threading.Thread(target=voice_loop, args=(assistant, model), daemon=True)
    thread.start()