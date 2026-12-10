"""Zaino AI - configuration handling.

Keys are never written into the source code. They come from config.json
(created on first run) or from environment variables.
"""

import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_PATH = os.path.join(ROOT, "config.json")

DEFAULTS = {
    "local": {
        "enabled": True,
        "base_url": "http://localhost:11434",
        "model": "llama3.2",
        "vision_model": "llama3.2-vision",
    },
    "cloud": {
        "enabled": True,
        "base_url": "https://ollama.com",
        "model": "gpt-oss:120b",
        "api_key": "",
    },
    "gemini": {
        "enabled": True,
        "model": "gemini-2.0-flash",
        "api_key": "",
    },
    "voice": {
        "language": "en-US",
        "transcribe": "auto",  # auto | whisper | google
        "speak_answers": True,
        "source": "system",  # system (speakers) | microphone
        "device": "",  # empty = the default device
        "energy_threshold": 0.006,
        "silence_seconds": 0.9,
    },
    "assistant": {
        "auto_answer": True,
        "answer_language": "English",
        "preferred": "local",  # local | cloud | gemini
        "context_files": [],
    },
    "ui": {
        "opacity": 0.97,
        "width": 640,
        "height": 620,
        "overlay": True,
    },
}


def _merge(base, extra):
    out = dict(base)
    for key, value in extra.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            out[key] = _merge(base[key], value)
        else:
            out[key] = value
    return out


def load():
    data = DEFAULTS
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as handle:
                data = _merge(DEFAULTS, json.load(handle))
        except (OSError, ValueError):
            data = DEFAULTS

    # Environment variables win over the file, so secrets can stay out of it.
    if os.environ.get("ZAINO_CLOUD_KEY"):
        data["cloud"]["api_key"] = os.environ["ZAINO_CLOUD_KEY"]
    if os.environ.get("GEMINI_API_KEY"):
        data["gemini"]["api_key"] = os.environ["GEMINI_API_KEY"]
    if os.environ.get("ZAINO_LOCAL_URL"):
        data["local"]["base_url"] = os.environ["ZAINO_LOCAL_URL"]
    return data


def save(data):
    try:
        with open(CONFIG_PATH, "w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2)
        try:
            os.chmod(CONFIG_PATH, 0o600)
        except OSError:
            pass
        return True
    except OSError:
        return False
