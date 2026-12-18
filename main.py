# main.py
# Keyboard input. The voice loop runs in the background.

from assistant import Assistant
from speech import load_model
from voice_loop import start_voice

HELP_TEXT = ("Commands: /help, /history, /clear, /forget, /quit, /q. "
             "Or say 'hey nova' to talk. Type 'ask ...' for a question.")


def print_history(memory) -> None:
    if not memory.history:
        print("No history yet.")
        return
    for entry in memory.last(10):
        print(f"[{entry['time']}] {entry['role']}: {entry['text']}")


def main() -> None:
    assistant = Assistant()
    model = load_model()
    start_voice(assistant, model)

    print(f"{assistant.bot.name} at your service! {HELP_TEXT}")

    try:
        while True:
            text = input("You: ").strip()
            if not text:
                continue

            if text == "/help":
                print(HELP_TEXT)
                continue
            if text == "/history":
                print_history(assistant.memory)
                continue
            if text == "/forget":
                with assistant.lock:
                    assistant.bot.reset_name()
                    assistant.memory.user_name = None
                    assistant.memory.save()
                print("Name forgotten. Old messages still mention it.")
                continue
            if text == "/clear":
                with assistant.lock:
                    assistant.memory.clear()
                print("History cleared.")
                continue
            if text in ["/quit", "/q"]:
                break

            reply = assistant.process(text, on_thinking=lambda: print("Nova is thinking..."))
            print(f"{assistant.bot.name}: {reply}")

    except (KeyboardInterrupt, EOFError):
        print()

    finally:
        assistant.save()
        print("Conversation saved. Goodbye!")


if __name__ == "__main__":
    main()
