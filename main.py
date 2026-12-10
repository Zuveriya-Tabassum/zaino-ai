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
from zaino import providers, screen, settings_ui, text as ztext, win32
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

    def _build_session_bar(self):
        bar = ctk.CTkFrame(self, fg_color="#16151D", corner_radius=0, height=38)
        bar.grid(row=1, column=0, sticky="ew")
        bar.grid_columnconfigure(3, weight=1)

        self.session_dot = ctk.CTkLabel(
            bar, text="●", font=("Segoe UI", 12), text_color=TEXT_DIM
        )
        self.session_dot.grid(row=0, column=0, padx=(14, 5), pady=8)

        self.session_label = ctk.CTkLabel(
            bar, text="Not started", font=("Segoe UI", 11), text_color=TEXT_SECONDARY
        )
        self.session_label.grid(row=0, column=1, padx=(0, 10), pady=8, sticky="w")

        self.timer = ctk.CTkLabel(
            bar,
            text="00:00",
            font=("Consolas", 13, "bold"),
            text_color=TEXT_PRIMARY,
        )
        self.timer.grid(row=0, column=2, padx=(0, 10), pady=8)

        self.start_btn = ctk.CTkButton(
            bar,
            text="▶ Start",
            width=76,
            height=26,
            font=("Segoe UI", 11),
            fg_color="transparent",
            hover_color=BG_USER,
            text_color=TEXT_SECONDARY,
            border_width=1,
            border_color=BORDER,
            corner_radius=6,
            command=self.start_session,
        )
        self.start_btn.grid(row=0, column=4, padx=(0, 4), pady=6)

        self.pause_btn = ctk.CTkButton(
            bar,
            text="⏸ Pause",
            width=76,
            height=26,
            font=("Segoe UI", 11),
            fg_color="transparent",
            hover_color=BG_USER,
            text_color=TEXT_SECONDARY,
            border_width=1,
            border_color=BORDER,
            corner_radius=6,
            state="disabled",
            command=self.pause_session,
        )
        self.pause_btn.grid(row=0, column=5, padx=(0, 4), pady=6)

        self.end_btn = ctk.CTkButton(
            bar,
            text="■ End",
            width=68,
            height=26,
            font=("Segoe UI", 11),
            fg_color="transparent",
            hover_color=STOP_BG,
            text_color=TEXT_SECONDARY,
            border_width=1,
            border_color=BORDER,
            corner_radius=6,
            state="disabled",
            command=self.end_session,
        )
        self.end_btn.grid(row=0, column=6, padx=(0, 10), pady=6)

        self._set_session_ui()

    def _build_action_bar(self):
        bar = ctk.CTkFrame(self, fg_color=BG_MAIN, corner_radius=0)
        bar.grid(row=2, column=0, sticky="ew", padx=10, pady=(6, 2))
        bar.grid_columnconfigure(3, weight=1)

        self.context_btn = ctk.CTkButton(
            bar,
            text="📄 Context",
            width=96,
            height=26,
            font=("Segoe UI", 11),
            fg_color="transparent",
            hover_color=BG_USER,
            text_color=TEXT_SECONDARY,
            border_width=1,
            border_color=BORDER,
            corner_radius=6,
            command=self.pick_documents,
        )
        self.context_btn.grid(row=0, column=0, padx=(4, 4))

        self.auto_switch = ctk.CTkSwitch(
            bar,
            text="Auto answer",
            font=("Segoe UI", 11),
            text_color=TEXT_SECONDARY,
            progress_color=ACCENT,
            width=110,
            command=self.toggle_auto,
        )
        self.auto_switch.grid(row=0, column=1, padx=(2, 8))
        if self.config_data.get("assistant", {}).get("auto_answer", True):
            self.auto_switch.select()

        self.model_menu = ctk.CTkOptionMenu(
            bar,
            values=self._model_values(),
            width=190,
            height=26,
            font=("Segoe UI", 11),
            fg_color=BG_INPUT,
            button_color=BG_USER,
            button_hover_color=BORDER,
            text_color=TEXT_SECONDARY,
            dropdown_fg_color=BG_INPUT,
            dropdown_text_color=TEXT_PRIMARY,
            command=self.change_model,
        )
        self.model_menu.grid(row=0, column=2, padx=(0, 8))

        self.overlay_btn = ctk.CTkButton(
            bar,
            text="◱ Float",
            width=78,
            height=26,
            font=("Segoe UI", 11),
            fg_color="transparent",
            hover_color=BG_USER,
            text_color=TEXT_SECONDARY,
            border_width=1,
            border_color=BORDER,
            corner_radius=6,
            command=self.toggle_overlay,
        )
        self.overlay_btn.grid(row=0, column=4, padx=(0, 4))

        self.notes_btn = ctk.CTkButton(
            bar,
            text="📝 Notes",
            width=74,
            height=26,
            font=("Segoe UI", 11),
            fg_color="transparent",
            hover_color=BG_USER,
            text_color=TEXT_SECONDARY,
            border_width=1,
            border_color=BORDER,
            corner_radius=6,
            command=self.make_notes,
        )
        self.notes_btn.grid(row=0, column=5, padx=(0, 4))

        ctk.CTkButton(
            bar,
            text="💾 Save",
            width=76,
            height=26,
            font=("Segoe UI", 11),
            fg_color="transparent",
            hover_color=BG_USER,
            text_color=TEXT_SECONDARY,
            border_width=1,
            border_color=BORDER,
            corner_radius=6,
            command=self.save_transcript,
        ).grid(row=0, column=6, padx=(0, 4))

        self._refresh_context_btn()

    def _build_chat(self):
        self.chat = ctk.CTkScrollableFrame(
            self,
            fg_color=BG_CHAT,
            corner_radius=0,
            scrollbar_button_color=BG_USER,
            scrollbar_button_hover_color=BORDER,
        )
        self.chat.grid(row=3, column=0, sticky="nsew")
        self.chat.grid_columnconfigure(0, weight=1)
        self.row = 0

    def _build_input(self):
        bottom = ctk.CTkFrame(self, fg_color=BG_MAIN, corner_radius=0)
        bottom.grid(row=4, column=0, sticky="ew")
        bottom.grid_columnconfigure(0, weight=1)

        box = ctk.CTkFrame(
            bottom,
            fg_color=BG_INPUT,
            corner_radius=12,
            border_color=BORDER,
            border_width=1,
        )
        box.grid(row=0, column=0, padx=14, pady=(6, 4), sticky="ew")
        box.grid_columnconfigure(0, weight=1)

        self.input = ctk.CTkEntry(
            box,
            placeholder_text="Ask Zaino anything...",
            height=42,
            font=("Segoe UI", 14),
            fg_color="transparent",
            border_width=0,
            text_color=TEXT_PRIMARY,
            placeholder_text_color=TEXT_DIM,
            corner_radius=10,
        )
        self.input.grid(row=0, column=0, padx=(14, 5), pady=4, sticky="ew")
        self.input.bind("<Return>", lambda event: self.send_question())

        ctk.CTkButton(
            box,
            text="📸",
            width=36,
            height=36,
            font=("Segoe UI", 16),
            fg_color="transparent",
            hover_color=BORDER,
            text_color=TEXT_SECONDARY,
            corner_radius=8,
            command=self.capture_screen,
        ).grid(row=0, column=1, padx=(0, 2), pady=4)

        self.send_btn = ctk.CTkButton(
            box,
            text="↑",
            width=36,
            height=36,
            font=("Segoe UI", 18, "bold"),
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            text_color="#ffffff",
            corner_radius=8,
            command=self.send_question,
        )
        self.send_btn.grid(row=0, column=2, padx=(0, 6), pady=4)

        self.stop_btn = ctk.CTkButton(
            box,
            text="■",
            width=36,
            height=36,
            font=("Segoe UI", 16, "bold"),
            fg_color=STOP_BG,
            hover_color="#662634",
            text_color="#FF8A8A",
            corner_radius=8,
            command=self.stop_generation,
        )

        ctk.CTkLabel(
            bottom,
            text=(
                "Ctrl+Shift+L listen  ·  Ctrl+Shift+P pause  ·  Ctrl+Shift+O float\n"
                "Ctrl+Shift+Z hide  ·  "
                "Ctrl+Shift+S screen  ·  Ctrl+Shift+V clipboard  ·  ↑/↓ opacity"
            ),
            font=("Segoe UI", 9),
            text_color=TEXT_DIM,
            justify="left",
        ).grid(row=1, column=0, padx=14, pady=(0, 6), sticky="w")

    # ==================== SESSION ====================

    def _set_session_ui(self):
        state = self.session_state
        colors = {
            "idle": TEXT_DIM,
            "running": "#34D399",
            "paused": "#FBBF24",
            "ended": TEXT_DIM,
        }
        words = {
            "idle": "Not started",
            "running": "Running",
            "paused": "Paused",
            "ended": "Ended",
        }
        try:
            self.session_dot.configure(text_color=colors.get(state, TEXT_DIM))
            self.session_label.configure(text=words.get(state, "Not started"))
            self.start_btn.configure(
                text="▶ Resume" if state == "paused" else "▶ Start"
            )
            self.pause_btn.configure(state="normal" if state == "running" else "disabled")
            self.end_btn.configure(
                state="normal" if state in ("running", "paused") else "disabled"
            )
        except Exception:
            pass

    def _accrue_time(self):
        now = time.time()
        if self.session_state == "running":
            self.session_elapsed += max(now - self._last_tick, 0.0)
        self._last_tick = now
        try:
            self.timer.configure(text=_clock(self.session_elapsed))
        except Exception:
            pass

    def _stop_listening(self):
        if self.listener.listening:
            self.listener.stop()
        try:
            self.voice.stop()
        except Exception:
            pass
        self.voice_mode = False
        try:
            self.listen_btn.configure(text="🎧 Listen", text_color=TEXT_SECONDARY)
        except Exception:
            pass

    def start_session(self):
        if self.session_state == "running":
            return
        if self.session_state in ("idle", "ended"):
            self.session_elapsed = 0.0
            self.timer.configure(text="00:00")
        self.session_state = "running"
        self._last_tick = time.time()
        self._set_session_ui()
        self.status.configure(text="Session running")
        self._overlay("set_status", "Running")
        if not self.listener.listening and not self.voice_mode:
            self.toggle_listen()

    def pause_session(self):
        if self.session_state != "running":
            return
        self._accrue_time()
        self.session_state = "paused"
        self._stop_listening()
        self._set_session_ui()
        self.status.configure(text="Session paused")
        self._overlay("set_listening", False)
        self._overlay("set_status", "Paused")

    def end_session(self):
        if self.session_state not in ("running", "paused"):
            return
        self._accrue_time()
        self.session_state = "ended"
        self._stop_listening()
        self._set_session_ui()
        self.status.configure(text="Session ended")
        self._overlay("set_listening", False)
        self._overlay("set_status", "Session ended")

    def toggle_pause(self):
        if self.session_state == "running":
            self.pause_session()
        elif self.session_state in ("paused", "idle", "ended"):
            self.start_session()

    def _tick(self):
        if self.session_state == "running":
            self._accrue_time()
        self.after(1000, self._tick)

    # ==================== MESSAGES ====================

    def add_user_bubble(self, text):
        row = ctk.CTkFrame(self.chat, fg_color=BG_USER, corner_radius=0)
        row.grid(row=self.row, column=0, sticky="ew")
        row.grid_columnconfigure(0, weight=1)

        inner = ctk.CTkFrame(row, fg_color="transparent")
        inner.pack(padx=20, pady=13, fill="x")

        ctk.CTkLabel(
            inner,
            text="You",
            font=("Segoe UI", 11, "bold"),
            text_color=USER_ACCENT,
        ).pack(anchor="w")
        ctk.CTkLabel(
            inner,
            text=text,
            font=("Segoe UI", 13),
            text_color=TEXT_PRIMARY,
            wraplength=540,
            justify="left",
        ).pack(anchor="w", pady=(4, 0))

        self.row += 1
        self._scroll_to_end()

    def add_ai_bubble(self, raw_text, label="Zaino"):
        text = ztext.clean_markdown(raw_text)

        row = ctk.CTkFrame(self.chat, fg_color=BG_AI, corner_radius=0)
        row.grid(row=self.row, column=0, sticky="ew")
        row.grid_columnconfigure(0, weight=1)

        inner = ctk.CTkFrame(row, fg_color="transparent")
        inner.pack(padx=20, pady=13, fill="x")

        ctk.CTkLabel(
            inner,
            text=f"◈ Zaino  ·  {label}",
            font=("Segoe UI", 11, "bold"),
            text_color=ACCENT,
        ).pack(anchor="w")

        body = ctk.CTkTextbox(
            inner,
            fg_color="transparent",
            font=("Segoe UI", 13),
            text_color=TEXT_PRIMARY,
            wrap="word",
            border_width=0,
            corner_radius=0,
            activate_scrollbars=False,
        )
        lines = text.count("\n") + len(text) // 55 + 2
        body.configure(height=min(max(lines * 23, 48), 420))
        body.pack(fill="x", pady=(6, 0))
        body.insert("1.0", text)

        copy_btn = ctk.CTkButton(
            inner,
            text="📋 Copy",
            width=76,
            height=26,
            font=("Segoe UI", 10),
            fg_color=BG_USER,
            hover_color=BORDER,
            text_color=TEXT_SECONDARY,
            corner_radius=5,
        )
        copy_btn.configure(command=lambda: self._copy(text, copy_btn))
        copy_btn.pack(anchor="w", pady=(8, 0))

        ctk.CTkFrame(self.chat, fg_color=BORDER, height=1).grid(
            row=self.row + 1, column=0, sticky="ew"
        )
        self.row += 2
        self._scroll_to_end()

    def _copy(self, text, button):
        self.clipboard_clear()
        self.clipboard_append(text)
        button.configure(text="✓ Copied")
        self.after(1500, lambda: button.configure(text="📋 Copy"))

    def add_thinking_bubble(self):
        row = ctk.CTkFrame(self.chat, fg_color=BG_AI, corner_radius=0)
        row.grid(row=self.row, column=0, sticky="ew")

        inner = ctk.CTkFrame(row, fg_color="transparent")
        inner.pack(padx=20, pady=13, fill="x")

        ctk.CTkLabel(
            inner,
            text="◈ Zaino",
            font=("Segoe UI", 11, "bold"),
            text_color=ACCENT,
        ).pack(anchor="w")
        ctk.CTkLabel(
            inner, text="Thinking...", font=("Segoe UI", 13), text_color=TEXT_DIM
        ).pack(anchor="w", pady=(6, 0))

        self.thinking_bubble = row
        self.row += 1
        self._scroll_to_end()

    def remove_thinking_bubble(self):
        if self.thinking_bubble is not None:
            self.thinking_bubble.destroy()
            self.thinking_bubble = None
            self.row = max(self.row - 1, 0)

    def _scroll_to_end(self):
        try:
            self.chat._parent_canvas.yview_moveto(1.0)
        except Exception:
            pass

    def clear_chat(self):
        self._stop_listening()
        self.session_state = "idle"
        self.session_elapsed = 0.0
        self._last_tick = time.time()
        self.timer.configure(text="00:00")
        self._set_session_ui()
        self._overlay("set_answer", "")
        self._overlay("set_question", "Press 🎧 and the answer appears here.")
        self.history.clear()
        self.transcript.clear()
        for widget in self.chat.winfo_children():
            widget.destroy()
        self.row = 0
        self.status.configure(text="New session")

    # ==================== TRANSCRIPT ====================

    def record(self, who, text):
        self.transcript.append({"time": _now(), "who": who, "text": text})
        if len(self.transcript) > 400:
            self.transcript = self.transcript[-400:]

    def transcript_text(self):
        if not self.transcript:
            return ""
        return "\n".join(
            f"[{line['time']}] {line['who']}: {line['text']}"
            for line in self.transcript
        )

    def save_transcript(self):
        if not self.transcript:
            self.status.configure(text="Nothing to save yet")
            return
        name = datetime.datetime.now().strftime("zaino-transcript-%Y%m%d-%H%M")
        path = filedialog.asksaveasfilename(
            title="Save transcript",
            defaultextension=".txt",
            initialfile=f"{name}.txt",
            filetypes=[("Text file", "*.txt")],
        )
        if not path:
            return
        header = (
            f"Zaino AI transcript\n"
            f"Date: {datetime.datetime.now().strftime('%d %b %Y %H:%M')}\n"
            f"Session time: {_clock(self.session_elapsed)}\n\n"
        )
        try:
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(header + self.transcript_text() + "\n")
            self.status.configure(text="Transcript saved")
        except OSError as error:
            self.status.configure(text=f"Save failed: {error}")

    # ==================== NOTES ====================

    def make_notes(self):
        if self.is_generating:
            return
        body = self.transcript_text() or "\n".join(
            f"{item['role']}: {item['content']}" for item in self.history
        )
        if not body.strip():
            self.status.configure(text="Nothing to summarize yet")
            return

        self.add_thinking_bubble()
        self._show_stop()
        self.status.configure(text="Writing notes...")

        prompt = (
            "Write short call notes from this transcript. Use three parts: "
            "Summary (two sentences), Key points (up to four bullets with •), "
            "Next steps (one or two lines). Plain text only.\n\n" + body[-6000:]
        )

        def work():
            answer, label = providers.generate(
                [
                    {
                        "role": "system",
                        "content": "You write short, clear call notes. Plain text only.",
                    },
                    {"role": "user", "content": prompt},
                ],
                config=self.config_data,
            )
            self.after(0, self.remove_thinking_bubble)
            self.after(0, self._show_send)
            if not answer:
                self.after(0, self.add_ai_bubble, label, "Error")
                self.after(0, lambda: self.status.configure(text="Notes failed"))
                return
            self.after(0, self.record, "Zaino", f"[Notes] {answer}")
            self.after(0, self.add_ai_bubble, answer, f"Notes · {label}")
            self.after(0, lambda: self.status.configure(text="Notes ready"))

        threading.Thread(target=work, daemon=True).start()

    # ==================== DOCUMENTS ====================

    def pick_documents(self):
        paths = filedialog.askopenfilenames(
            title="Add a resume, job description or notes",
            filetypes=[
                ("Documents", "*.txt *.md *.markdown *.pdf *.csv *.log"),
                ("All files", "*.*"),
            ],
        )
        if not paths:
            return

        current = list(self.config_data.get("assistant", {}).get("context_files", []))
        for path in paths:
            if path not in current:
                current.append(path)
        self.config_data.setdefault("assistant", {})["context_files"] = current
        zconfig.save(self.config_data)

        self.documents = zcontext.load_documents(current)
        self._refresh_context_btn()
        self.status.configure(text=f"Context: {len(current)} file(s)")

    def _refresh_context_btn(self):
        files = self.config_data.get("assistant", {}).get("context_files", [])
        count = len(files)
        text = "📄 Context" if count == 0 else f"📄 Context ({count})"
        try:
            self.context_btn.configure(text=text)
        except Exception:
            pass

    # ==================== MODELS ====================

    def _model_values(self):
        local = self.config_data.get("local", {})
        cloud = self.config_data.get("cloud", {})
        gemini = self.config_data.get("gemini", {})
        return [
            f"local · {local.get('model', 'llama3.2')}",
            f"cloud · {cloud.get('model', 'gpt-oss:120b')}",
            f"gemini · {gemini.get('model', 'gemini-2.0-flash')}",
        ]

    def _load_models(self):
        base_url = self.config_data.get("local", {}).get("base_url", "")

        def work():
            names = providers.list_local_models(base_url)
            if not names:
                return
            values = [f"local · {name}" for name in names[:12]]
            values += self._model_values()[1:]
            self.after(0, lambda: self._set_model_values(values))

        threading.Thread(target=work, daemon=True).start()

    def _set_model_values(self, values):
        try:
            self.model_menu.configure(values=values)
        except Exception:
            pass

    def change_model(self, choice):
        if " · " not in choice:
            return
        provider, model = choice.split(" · ", 1)
        provider = provider.strip()
        model = model.strip()

        if provider == "local":
            self.config_data["local"]["model"] = model
            self.config_data["assistant"]["preferred"] = "local"
        elif provider == "cloud":
            self.config_data["cloud"]["model"] = model
            self.config_data["assistant"]["preferred"] = "cloud"
        else:
            self.config_data["gemini"]["model"] = model
            self.config_data["assistant"]["preferred"] = "gemini"

        zconfig.save(self.config_data)
        self.status.configure(text=f"Model: {provider} · {model}")

    def toggle_auto(self):
        on = bool(self.auto_switch.get())
        self.config_data.setdefault("assistant", {})["auto_answer"] = on
        zconfig.save(self.config_data)
        self.status.configure(text="Auto answer on" if on else "Auto answer off")

    # ==================== ASKING ====================

    def send_question(self):
        question = self.input.get().strip()
        if not question:
            return
        self.input.delete(0, "end")
        self._ask(question, question)

    def _ask(self, question, display=None):
        self.add_user_bubble(display or question)
        self.record("You", question)
        self.add_thinking_bubble()
        self._overlay("set_thinking")
        self._show_stop()
        self.status.configure(text="Thinking...")
        self.history.append({"role": "user", "content": question})
        self.history = ztext.clip_history(self.history)

        thread = threading.Thread(
            target=self._run_query, args=(list(self.history),), daemon=True
        )
        thread.start()

    def _system_prompt(self):
        base = (
            "You are Zaino, a live assistant on a call or in a meeting. "
            "Write the words the user can say next: first person, short sentences, "
            "plain English, ready to speak out loud. "
            "If it is a coding question, give the complete solution. "
            "If it is a multiple choice question, give the answer and one short reason. "
            "Do not use markdown. Use plain text and • for bullets. "
            "Do not make up facts that are not in the conversation or the documents. "
            "If you need to see the screen, reply with exactly [TAKE_SCREENSHOT]"
        )
        language = self.config_data.get("assistant", {}).get("answer_language", "English")
        return {
            "role": "system",
            "content": zcontext.build_system_prompt(base, self.documents, language),
        }

    def _run_query(self, history):
        answer, label = providers.generate(
            [self._system_prompt()] + history,
            config=self.config_data,
            status=lambda name: self.after(
                0, lambda: self.status.configure(text=f"{name}...")
            ),
        )

        if self.cancel_event.is_set():
            return

        self.after(0, self.remove_thinking_bubble)
        self.after(0, self._show_send)

        if not answer:
            self.after(0, self.add_ai_bubble, label, "Error")
            self.after(0, lambda: self.status.configure(text="No answer"))
            self.after(0, self._overlay, "set_answer", "No answer. Check the model and the key.")
            return

        if "[TAKE_SCREENSHOT]" in answer:
            self.after(0, lambda: self.status.configure(text="Taking a screenshot..."))
            self.after(100, self.capture_screen)
            return

        self.history.append({"role": "assistant", "content": answer})
        self.history = ztext.clip_history(self.history)
        self.after(0, self.record, "Zaino", answer)
        self.after(0, self.add_ai_bubble, answer, label)
        self.after(0, lambda: self.status.configure(text="Ready"))
        self.after(0, self._overlay, "set_answer", answer)
        self.after(0, self._overlay, "set_status", "Ready")
        if self.voice_mode:
            spoken = ztext.clean_markdown(answer)
            # Do not transcribe Zaino's own voice from the speakers.
            self.listener.pause_for(min(len(spoken) / 14.0, 45) + 2)
            self.voice.speak(spoken)

    def _show_stop(self):
        self.is_generating = True
        self.cancel_event.clear()
        self.send_btn.grid_forget()
        self.stop_btn.grid(row=0, column=2, padx=(0, 6), pady=4)

    def _show_send(self):
        self.is_generating = False
        self.stop_btn.grid_forget()
        self.send_btn.grid(row=0, column=2, padx=(0, 6), pady=4)

    def stop_generation(self):
        self.cancel_event.set()
        self._show_send()
        self.remove_thinking_bubble()
        self.status.configure(text="Stopped")

    # ==================== LISTEN ====================

    def _on_voice_text(self, text):
        def handle():
            self.record("Them", text)
            self._overlay("set_question", text)
            auto = bool(self.config_data.get("assistant", {}).get("auto_answer", True))
            if auto and ztext.looks_like_question(text):
                self._ask(text, f"🎧 {text}")
            else:
                self.add_user_bubble(f"🎧 {text}")
                self._overlay("set_status", "Heard. Press Enter to answer")
                if not auto:
                    self.input.delete(0, "end")
                    self.input.insert(0, text)
                    self.status.configure(text="Press Enter to answer")

        self.after(0, handle)

    def toggle_listen(self):
        if self.listener.listening:
            self.listener.stop()
            self.voice_mode = False
            self.listen_btn.configure(text="🎧 Listen", text_color=TEXT_SECONDARY)
            self.status.configure(text="Listening off")
            self._overlay("set_listening", False)
            return

        if self.listener.start():
            self._begin_if_needed()
            self.voice_mode = True
            self.listen_btn.configure(text="🛑 Listen", text_color=ACCENT)
            heard = "system audio" if self._listen_source() == "system" else "microphone"
            self.status.configure(text=f"Listening to {heard}")
            self._overlay("set_listening", True)
            self._overlay("set_status", f"Listening to {heard}")
            return

        # No system audio device: fall back to the microphone engine.
        if self.voice.start():
            self._begin_if_needed()
            self.voice_mode = True
            self.listen_btn.configure(text="🛑 Listen", text_color=ACCENT)
            self.status.configure(text="Listening to microphone")
            self._overlay("set_listening", True)
            self._overlay("set_status", "Listening to microphone")
            return

        self.status.configure(text=self.listener.status)
        self._overlay("set_status", self.listener.status)

    def _listen_source(self):
        return str(self.config_data.get("voice", {}).get("source", "system")).lower()

    def _begin_if_needed(self):
        """A new listen also starts or resumes the session clock."""
        if self.session_state in ("idle", "ended"):
            self.session_elapsed = 0.0
            self.timer.configure(text="00:00")
            self.session_state = "running"
            self._last_tick = time.time()
            self._set_session_ui()
        elif self.session_state == "paused":
            self.session_state = "running"
            self._last_tick = time.time()
            self._set_session_ui()

    # ==================== FLOAT PANEL ====================

    def _overlay(self, name, *args):
        overlay = self.overlay
        if overlay is None:
            return
        try:
            getattr(overlay, name)(*args)
        except Exception:
            pass

    def toggle_overlay(self):
        if self.overlay is not None:
            try:
                self.overlay.destroy()
            except Exception:
                pass
            self.overlay = None
            self.overlay_btn.configure(text="◱ Float")
            self.status.configure(text="Float panel off")
            self._save_overlay_state(False)
            return

        self.overlay = ZainoOverlay(
            self,
            on_listen=self.toggle_listen,
            on_screen=self.capture_screen,
            on_close=self.toggle_overlay,
        )
        self.overlay.set_listening(bool(self.listener.listening or self.voice_mode))
        self.overlay.set_status("Listening" if self.voice_mode else "Ready")
        self.overlay.raise_now()
        self.overlay_btn.configure(text="◱ Float on")
        self.status.configure(text="Float panel on")
        self._save_overlay_state(True)

    def _save_overlay_state(self, on):
        self.config_data.setdefault("ui", {})["overlay"] = bool(on)
        zconfig.save(self.config_data)

    # ==================== SCREEN ====================

    def capture_screen(self):
        extra = self.input.get().strip()
        self.input.delete(0, "end")

        self._park_window()
        self.after(250, lambda: self._grab_and_ask(extra))

    def _park_window(self):
        """Move the main window off the screen, but keep it open.

        The float panel is a child window. It is hidden when the main window
        is withdrawn. A move keeps it on the screen, so you can still read it.
        """
        if self.hidden or self._parked_pos is not None:
            return
        try:
            self._parked_pos = (self.winfo_x(), self.winfo_y())
            self.geometry("+{-20000}+{-20000}")
            self.update_idletasks()
        except Exception:
            self._parked_pos = None

    def _unpark_window(self):
        parked = self._parked_pos
        self._parked_pos = None
        if parked is None or self.hidden:
            return
        x, y = parked
        try:
            self.geometry(f"+{int(x)}+{int(y)}")
        except Exception:
            pass

    def _grab_and_ask(self, extra):
        image = None
        try:
            image = screen.capture()
        except Exception:
            image = None

        self._unpark_window()
        self.lift()
        self._overlay("lift")

        if image is None:
            self.add_ai_bubble("I could not read the screen.", "Error")
            return

        label = "📸 Screenshot" + (f" — {extra}" if extra else "")
        self.add_user_bubble(label)
        self.record("You", label)
        self.add_thinking_bubble()
        self._show_stop()
        self.status.configure(text="Reading the screen...")

        prompt = (
            "Look at this screen and answer the question on it. "
            "If it is code, give the complete solution. "
            "If it is a multiple choice question, name the answer and give one reason."
        )
        if extra:
            prompt += f"\n\nMy note: {extra}"

        threading.Thread(
            target=self._run_screenshot, args=(image, prompt), daemon=True
        ).start()

    def _run_screenshot(self, image, prompt):
        encoded = None
        try:
            encoded = screen.to_base64(image)
        except Exception:
            encoded = None

        answer = ""
        label = "Screen"
        if encoded:
            messages = [self._system_prompt()] + list(self.history) + [
                {"role": "user", "content": prompt}
            ]
            answer, label = providers.generate(
                messages,
                images=[encoded],
                config=self.config_data,
                status=lambda name: self.after(
                    0, lambda: self.status.configure(text=f"{name}...")
                ),
            )

        if not answer:
            extracted = screen.ocr_text(image)
            if extracted:
                text_prompt = f"Screen text:\n{extracted}\n\n{prompt}"
                messages = [self._system_prompt()] + list(self.history) + [
                    {"role": "user", "content": text_prompt}
                ]
                answer, label = providers.generate(
                    messages,
                    config=self.config_data,
                    status=lambda name: self.after(
                        0, lambda: self.status.configure(text=f"OCR · {name}...")
                    ),
                )

        if self.cancel_event.is_set():
            return

        self.after(0, self.remove_thinking_bubble)
        self.after(0, self._show_send)

        if not answer:
            self.after(
                0,
                self.add_ai_bubble,
                "I could not read the screen. Type the question.",
                "Error",
            )
            self.after(0, lambda: self.status.configure(text="Screen read failed"))
            return

        self.after(0, self.record, "Zaino", answer)
        self.after(0, self.add_ai_bubble, answer, label)
        self.after(0, lambda: self.status.configure(text="Ready"))
        self.after(0, self._overlay, "set_answer", answer)
        self.after(0, self._overlay, "set_status", "Ready")

    # ==================== CLIPBOARD ====================

    def query_clipboard(self):
        if self.hidden:
            self.show_window()
        try:
            text = self.clipboard_get().strip()
        except Exception:
            text = ""
        if not text:
            self.status.configure(text="The clipboard has no text")
            return
        self._ask(text, f"📋 {text[:120]}")

    # ==================== WINDOW ====================

    def _start_drag(self, event):
        self.drag_x = event.x
        self.drag_y = event.y

    def _do_drag(self, event):
        x = self.winfo_x() + (event.x - self.drag_x)
        y = self.winfo_y() + (event.y - self.drag_y)
        self.geometry(f"+{x}+{y}")

    def show_window(self):
        self.deiconify()
        self.attributes("-alpha", self.current_alpha)
        self.lift()
        self.hidden = False

    def hide_window(self):
        self.withdraw()
        self.hidden = True

    def toggle_window(self):
        if self.hidden:
            self.show_window()
        else:
            self.hide_window()

    def change_opacity(self, delta):
        self.current_alpha = min(max(self.current_alpha + delta, 0.25), 1.0)
        if not self.hidden:
            self.attributes("-alpha", self.current_alpha)
        self.status.configure(text=f"Opacity {int(self.current_alpha * 100)}%")

    def _hide_from_taskbar(self):
        """Keep the helper out of the Alt-Tab list. Windows only."""
        win32.tool_window(self)

    def _keep_on_top(self):
        """Put the window back on top when another app goes above it."""
        if not self.hidden:
            try:
                self.attributes("-topmost", True)
            except Exception:
                pass
            win32.topmost(self)
        if self.overlay is not None:
            try:
                self.overlay.raise_now()
            except Exception:
                pass
        self.after(2000, self._keep_on_top)

    # ==================== HOTKEYS ====================

    def _start_hotkeys(self):
        def listen():
            with keyboard.GlobalHotKeys(
                {
                    "<ctrl>+<shift>+z": self.toggle_window,
                    "<ctrl>+<shift>+l": lambda: self.after(0, self.toggle_listen),
                    "<ctrl>+<shift>+p": lambda: self.after(0, self.toggle_pause),
                    "<ctrl>+<shift>+o": lambda: self.after(0, self.toggle_overlay),
                    "<ctrl>+<shift>+s": lambda: self.after(0, self.capture_screen),
                    "<ctrl>+<shift>+v": lambda: self.after(0, self.query_clipboard),
                    "<ctrl>+<shift>+n": lambda: self.after(0, self.make_notes),
                    "<ctrl>+<shift>+<up>": lambda: self.after(
                        0, self.change_opacity, 0.05
                    ),
                    "<ctrl>+<shift>+<down>": lambda: self.after(
                        0, self.change_opacity, -0.05
                    ),
                }
            ) as hotkeys:
                hotkeys.join()

        threading.Thread(target=listen, daemon=True).start()

    # ==================== SETTINGS ====================

    def open_settings(self):
        settings_ui.open_settings(self)


def main():
    ctk.set_appearance_mode("dark")
    app = ZainoApp()
    app.mainloop()


if __name__ == "__main__":
    main()
