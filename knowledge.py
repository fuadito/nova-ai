# knowledge.py
# This file contains DATA only. No functions, no logic, no classes. Just data.
# Keeping this file separate from logic  means you can teach the AI new knowledge 
# without having touching the logic.

# INTENTS is a dictionary. Each key is an intent name (a label for a category of messages), and each value is another dictionary with:
# "keywords": words or phrases that signal the intent, and
# "responses": possible responses the AI can give when it detects that intent.
INTENTS = {
    "greeting": {
        "keywords": ["hello", "hi", "hey", "greetings", "good morning", "good afternoon", "good evening"],
        "responses": ["Hello! How can I help you today?", "Hi there! What can I do for you?", "Hey! How's it going?", "Greetings! How can I assist you?",
        ],

    },

    "identity": {
        "keywords": ["who are you", "your name", "what is your name", "what s your name", "tell me about yourself", "introduce yourself"],
        "responses": ["I am Nova, a Linux navigation chatbot with text and voice inputs"],
    },

    


    "thanks": {
        "keywords": ["thanks", "thank you", "thanks a lot", "thanks for helping", "you are the best", "you have been very helpful", "you ve been very helpful"],
        "responses": ["You're welcome! I'm glad I could help.", "No problem! If you have any more questions, feel free to ask.", "Anytime! I'm here to assist you."],
    },

    "goodbye": {
        # Keywords have no punctuation, because normalize() removes it first.
        # Bare "later" and "tomorrow" are left out, so "do it later" doesn't end the chat.
        "keywords": ["goodbye", "bye", "that is all", "that s all", "peace out", "see you later", "talk later"],
        "responses": ["Goodbye! Have a great day!", "Bye! Take care and come back if you have more questions.", "See you later! Feel free to reach out if you need assistance.", "later! I'm here whenever you need help."],
    },
}

# used when the AI doesn't understand the user's input or can't find a matching intent
FALLBACK_RESPONSES = [
    "I'm not sure I understand. Could you please rephrase that?",
    "Interesting! Can you tell me more?",
    "I'm still learning, and I don't have an answer for that yet. Can you ask something else?",
    "I apologize, but I don't have information on that topic.",
]