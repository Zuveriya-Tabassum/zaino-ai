"""Zaino AI - a live assistant for calls, interviews and meetings.

Runs as a small window on top of your other windows. It listens to the sound
of the call itself (system audio), reads the screen when you ask, and writes
what you can say next. A small float panel shows the answer over any app.

No session limit and no credits: a session runs until you close the window.
Answers come from Ollama on your computer, or from a cloud provider after you
add a key in Settings.
"""

import datetime
import threading
import time
from tkinter import filedialog

import customtkinter as ctk
from pynput import keyboard

from zaino import config as zconfig
from zaino import context as zcontext
from zaino import providers, screen, text as ztext, win32
from zaino.audio import AudioListener
from zaino.overlay import ZainoOverlay
from zaino.voice import VoiceEngine

VERSION = "1.2.0"

# ---------- palette ----------
BG_MAIN = "#14131A"
BG_CHAT = "#181721"
BG_USER = "#1F1E2A"
BG_AI = "#1B1A24"
BG_INPUT = "#211F2C"
BG_TOPBAR = "#100F15"
ACCENT = "#8B5CF6"
ACCENT_HOVER = "#7C3AED"
TEXT_PRIMARY = "#EDEBF2"
TEXT_SECONDARY = "#9A96A8"
TEXT_DIM = "#6C6879"
BORDER = "#2A2836"
USER_ACCENT = "#C4B5FD"
STOP_BG = "#4A1D28"

SPEECH_LANGUAGES = {
    "English (US)": "en-US",
    "English (UK)": "en-GB",
    "Spanish": "es-ES",
    "French": "fr-FR",
    "German": "de-DE",
    "Portuguese (BR)": "pt-BR",
    "Italian": "it-IT",
    "Dutch": "nl-NL",
    "Polish": "pl-PL",
    "Turkish": "tr-TR",
    "Hindi": "hi-IN",
    "Arabic": "ar-SA",
    "Japanese": "ja-JP",
    "Korean": "ko-KR",
    "Chinese (CN)": "zh-CN",
}

ANSWER_LANGUAGES = [
    "English",
    "Spanish",
    "French",
    "German",
    "Portuguese",
    "Italian",
    "Dutch",
    "Polish",
    "Turkish",
    "Hindi",
    "Arabic",
    "Japanese",
    "Korean",
    "Chinese",
]


def _clock(total_seconds):
    minutes, seconds = divmod(int(total_seconds), 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{seconds:02d}"
    return f"{minutes:02d}:{seconds:02d}"


def _now():
    return datetime.datetime.now().strftime("%H:%M")


class ZainoApp(ctk.CTk):
    # No title bar, so skip the CustomTkinter title bar colour code.
    # That code hides and shows the window again, and that drops "topmost".
    _deactivate_windows_window_header_manipulation = True

    def __init__(self):
        super().__init__()

        self.config_data = zconfig.load()
        assistant = self.config_data.get("assistant", {})
        ui = self.config_data.get("ui", {})

        self.title("Zaino AI")
        self.geometry(
            f"{int(ui.get('width', 660))}x{int(ui.get('height', 660))}+360+40"
        )
        self.minsize(520, 460)
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.configure(fg_color=BG_MAIN)

        self.current_alpha = float(ui.get("opacity", 0.97))
        self.hidden = False
        self.history = []
        self.transcript = []
        self.documents = zcontext.load_documents(assistant.get("context_files", []))
        self.is_generating = False
        self.cancel_event = threading.Event()
        self.session_state = "idle"  # idle | running | paused | ended
        self.session_elapsed = 0.0
        self._last_tick = time.time()
        self.drag_x = 0
        self.drag_y = 0
        self.thinking_bubble = None

        self.voice = VoiceEngine(
            self.config_data.get("voice", {}), on_text=self._on_voice_text
        )
        self.listener = AudioListener(
            self.config_data.get("voice", {}), on_text=self._on_voice_text
        )
        self.voice_mode = False
        self.overlay = None
        self._parked_pos = None

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        self._build_top_bar()
        self._build_session_bar()
        self._build_action_bar()
        self._build_chat()
        self._build_input()
        self._start_hotkeys()

        self.after(200, self._hide_from_taskbar)
        self.after(500, self._load_models)
        self.after(1000, self._tick)
        self.after(1500, self._keep_on_top)
        if self.config_data.get("ui", {}).get("overlay", True):
            self.after(600, self.toggle_overlay)

    # ==================== UI ====================

    def _build_top_bar(self):
        bar = ctk.CTkFrame(self, fg_color=BG_TOPBAR, height=48, corner_radius=0)
        bar.grid(row=0, column=0, sticky="ew")
        bar.grid_columnconfigure(2, weight=1)

        ctk.CTkLabel(
            bar,
            text="◈ Zaino AI",
            font=("Segoe UI", 15, "bold"),
            text_color=ACCENT,
        ).grid(row=0, column=0, padx=(14, 8), pady=10, sticky="w")

        ctk.CTkLabel(
            bar,
            text="No limits",
            font=("Segoe UI", 10, "bold"),
            text_color=TEXT_PRIMARY,
            fg_color="#25304A",
            corner_radius=6,
            padx=8,
        ).grid(row=0, column=1, padx=(0, 10), pady=10, sticky="w")

        self.status = ctk.CTkLabel(
            bar, text="Ready", font=("Segoe UI", 10), text_color=TEXT_DIM
        )
        self.status.grid(row=0, column=2, padx=6, pady=10, sticky="e")

        ctk.CTkButton(
            bar,
            text="＋ New",
            width=62,
            height=28,
            font=("Segoe UI", 11),
            fg_color="transparent",
            hover_color=BG_USER,
            text_color=TEXT_SECONDARY,
            border_width=1,
            border_color=BORDER,
            corner_radius=6,
            command=self.clear_chat,
        ).grid(row=0, column=4, padx=(0, 5), pady=10)

        self.listen_btn = ctk.CTkButton(
            bar,
            text="🎧 Listen",
            width=88,
            height=28,
            font=("Segoe UI", 11),
            fg_color="transparent",
            hover_color=BG_USER,
            text_color=TEXT_SECONDARY,
            border_width=1,
            border_color=BORDER,
            corner_radius=6,
            command=self.toggle_listen,
        )
        self.listen_btn.grid(row=0, column=5, padx=(0, 5), pady=10)

        ctk.CTkButton(
            bar,
            text="⚙",
            width=30,
            height=28,
            font=("Segoe UI", 13),
            fg_color="transparent",
            hover_color=BG_USER,
            text_color=TEXT_SECONDARY,
            corner_radius=6,
            command=self.open_settings,
        ).grid(row=0, column=6, padx=(0, 5), pady=10)

        ctk.CTkButton(
            bar,
            text="✕",
            width=28,
            height=28,
            font=("Segoe UI", 13, "bold"),
            fg_color="transparent",
            hover_color="#5C1A1A",
            text_color=TEXT_DIM,
            corner_radius=6,
            command=self.hide_window,
        ).grid(row=0, column=7, padx=(0, 10), pady=10)

        bar.bind("<Button-1>", self._start_drag)
        bar.bind("<B1-Motion>", self._do_drag)
