"""Small text helpers for Zaino AI."""

import re


def clean_markdown(text):
    """Turn model markdown into plain text for the chat window."""
    text = re.sub(r"<think.*?>.*?</think.*?>", "", text, flags=re.DOTALL)
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"__(.+?)__", r"\1", text)
    text = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"\1", text)
    text = re.sub(r"^#{1,6}\s*", "", text, flags=re.MULTILINE)
    text = re.sub(r"```\w*\n?", "", text)
    text = re.sub(r"`(.+?)`", r"\1", text)
    text = re.sub(r"^[\-\*]\s+", "• ", text, flags=re.MULTILINE)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def clip_history(messages, limit=20):
    return messages[-limit:]


def looks_like_question(text):
    clean = text.strip()
    if len(clean) < 8:
        return False
    if "?" in clean:
        return True
    starters = (
        "what", "how", "why", "when", "where", "who", "which", "can you",
        "could you", "would you", "should", "do you", "are you", "is it",
        "tell me", "walk me", "describe", "explain",
    )
    return clean.lower().startswith(starters)
