# test_bot.py
# Automated tests. Each function checks one behaviour.
# If an assert statement fails, Python stops and reports the problem.

from bot import ChatBot, find_intent, normalize
from knowledge import FALLBACK_RESPONSES, INTENTS


def test_normalize():
    # assert means: "this must be true, or crash with error."
    assert normalize("Hello, WORLD!!") == "hello world"


def test_find_intent_greeting():
    assert find_intent("Hi there") == "greeting"
    # Boundary test: 'hi' appears inside 'this' but must not match.
    assert find_intent("this is nice") is None


def test_find_intent_thanks_and_identity():
    assert find_intent("Thank you so much") == "thanks"
    assert find_intent("what's your name") == "identity"


def test_goodbye_phrases_match():
    assert find_intent("peace out") == "goodbye"
    assert find_intent("bye") == "goodbye"
    assert find_intent("That's all") == "goodbye"


def test_later_alone_is_not_goodbye():
    assert find_intent("I'll do it later") is None
    assert find_intent("remind me tomorrow") is None


def test_every_keyword_is_already_normalized():
    # normalize() strips punctuation, so a keyword with an apostrophe or
    # capital letter could never match.
    for name, data in INTENTS.items():
        for keyword in data["keywords"]:
            assert keyword == normalize(keyword), f"{name}: {keyword!r}"

def test_name_memory():
    bot = ChatBot()
    bot.reply("my name is ana")
    assert bot.user_name == "Ana"


def test_reply_known_returns_none_when_nothing_matches():
    bot = ChatBot()
    assert bot.reply_known("what is the tallest mountain") is None
    assert bot.reply_known("hello") in INTENTS["greeting"]["responses"]
    assert bot.reply_known("my name is ana") == "Nice to meet you, Ana!"


def test_reply_still_falls_back_for_unknown_text():
    bot = ChatBot()
    assert bot.reply("what is the tallest mountain") in FALLBACK_RESPONSES
    assert bot.fallback() in FALLBACK_RESPONSES


# Run every test when this file is executed directly

if __name__ == "__main__":
    test_normalize()
    test_find_intent_greeting()
    test_find_intent_thanks_and_identity()
    test_goodbye_phrases_match()
    test_later_alone_is_not_goodbye()
    test_every_keyword_is_already_normalized()
    test_name_memory()
    test_reply_known_returns_none_when_nothing_matches()
    test_reply_still_falls_back_for_unknown_text()
    print("All test passed!")