"""Start Zaino AI and write any startup error to zaino-error.log.

run.bat starts this file with pythonw, so a crash would show nothing.
This file keeps the message, and shows a small Windows dialog.
"""

import os
import sys
import traceback

ROOT = os.path.dirname(os.path.abspath(__file__))
LOG_PATH = os.path.join(ROOT, "zaino-error.log")


def _show_message(text):
    try:
        import ctypes

        ctypes.windll.user32.MessageBoxW(0, text, "Zaino AI", 0x10)
    except Exception:
        print(text)


def main():
    os.chdir(ROOT)
    sys.path.insert(0, ROOT)
    try:
        import main as zaino_main

        zaino_main.main()
    except Exception:
        with open(LOG_PATH, "w", encoding="utf-8") as handle:
            traceback.print_exc(file=handle)
        _show_message(
            "Zaino AI stopped with a startup error.\n\n"
            f"Details are in {LOG_PATH}\n\n"
            "Common fixes:\n"
            "- Run setup.bat again.\n"
            "- Install Python 3.10 or newer.\n"
            "- Install Ollama from https://ollama.com"
        )
        raise


if __name__ == "__main__":
    main()
