"""The floating panel of Zaino AI.

A small always-on-top window that shows the last question and the answer.
It floats over the call, the meeting or the video, and it does not take the
focus away from the app you are in.
"""

import customtkinter as ctk

from zaino import text as ztext
from zaino import win32

BG = "#14131A"
BG_HEAD = "#100F15"
BG_BODY = "#181721"
ACCENT = "#8B5CF6"
TEXT = "#EDEBF2"
DIM = "#9A96A8"
BORDER = "#2A2836"
WIDTH = 440
HEIGHT = 210


class ZainoOverlay(ctk.CTkToplevel):
    # The panel has no title bar. This stops CustomTkinter from hiding and
    # showing it again, which would drop the panel below other windows.
    _deactivate_windows_window_header_manipulation = True

    def __init__(self, master, on_listen=None, on_screen=None, on_close=None):
        super().__init__(master)
        self.on_listen = on_listen
        self.on_screen = on_screen
        self.on_close = on_close
        self._drag_x = 0
        self._drag_y = 0
        self._resize_y = 0
        self._resize_height = HEIGHT

        x = max(self.winfo_screenwidth() - WIDTH - 40, 20)
        self.geometry(f"{WIDTH}x{HEIGHT}+{x}+70")
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.attributes("-alpha", 0.98)
        self.configure(fg_color=BG)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self._build_header()
        self._build_body()
        self.deiconify()
        self.lift()
        self.after(200, self._hide_from_taskbar)
        self.after(400, self.raise_now)

    # ---------- build ----------

    def _build_header(self):
        head = ctk.CTkFrame(self, fg_color=BG_HEAD, height=34, corner_radius=0)
        head.grid(row=0, column=0, sticky="ew")
        head.grid_columnconfigure(2, weight=1)
        head.bind("<Button-1>", self._start_drag)
        head.bind("<B1-Motion>", self._do_drag)

        ctk.CTkLabel(
            head, text="◈ Zaino", font=("Segoe UI", 12, "bold"), text_color=ACCENT
        ).grid(row=0, column=0, padx=(12, 6), pady=6, sticky="w")

        self.status = ctk.CTkLabel(
            head, text="Ready", font=("Segoe UI", 10), text_color=DIM
        )
        self.status.grid(row=0, column=1, padx=(0, 8), pady=6, sticky="w")
        self.status.bind("<Button-1>", self._start_drag)
        self.status.bind("<B1-Motion>", self._do_drag)

        self.listen_btn = ctk.CTkButton(
            head,
            text="🎧",
            width=28,
            height=22,
            font=("Segoe UI", 12),
            fg_color="transparent",
            hover_color=BG_BODY,
            text_color=DIM,
            corner_radius=5,
            command=self._press_listen,
        )
        self.listen_btn.grid(row=0, column=3, padx=(0, 4))

        ctk.CTkButton(
            head,
            text="📸",
            width=28,
            height=22,
            font=("Segoe UI", 12),
            fg_color="transparent",
            hover_color=BG_BODY,
            text_color=DIM,
            corner_radius=5,
            command=self._press_screen,
        ).grid(row=0, column=4, padx=(0, 4))

        ctk.CTkButton(
            head,
            text="✕",
            width=26,
            height=22,
            font=("Segoe UI", 11, "bold"),
            fg_color="transparent",
            hover_color="#5C1A1A",
            text_color=DIM,
            corner_radius=5,
            command=self._press_close,
        ).grid(row=0, column=5, padx=(0, 6))

    def _build_body(self):
        body = ctk.CTkFrame(self, fg_color=BG_BODY, corner_radius=0)
        body.grid(row=1, column=0, sticky="nsew")
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(1, weight=1)
        body.bind("<Button-1>", self._start_drag)
        body.bind("<B1-Motion>", self._do_drag)

        self.question = ctk.CTkLabel(
            body,
            text="Press 🎧 and the answer appears here.",
            font=("Segoe UI", 10),
            text_color=DIM,
            wraplength=WIDTH - 24,
            justify="left",
            anchor="w",
        )
        self.question.grid(row=0, column=0, padx=12, pady=(8, 2), sticky="ew")
        self.question.bind("<Button-1>", self._start_drag)
        self.question.bind("<B1-Motion>", self._do_drag)

        self.answer = ctk.CTkTextbox(
            body,
            fg_color="transparent",
            font=("Segoe UI", 13),
            text_color=TEXT,
            wrap="word",
            border_width=0,
            corner_radius=0,
            activate_scrollbars=False,
        )
        self.answer.grid(row=1, column=0, padx=8, pady=(0, 4), sticky="nsew")
        self.answer.insert("1.0", "")
        self.answer.configure(state="disabled")

        grip = ctk.CTkLabel(body, text="⌟", font=("Segoe UI", 12), text_color=DIM)
        grip.grid(row=1, column=0, padx=(0, 6), pady=(0, 0), sticky="se")
        grip.bind("<Button-1>", self._start_resize)
        grip.bind("<B1-Motion>", self._do_resize)

    # ---------- text ----------

    def set_question(self, text):
        short = ztext.clean_markdown(text or "")
        if len(short) > 220:
            short = short[:217] + "..."
        self.question.configure(text=short or "")

    def set_answer(self, text):
        clean = ztext.clean_markdown(text or "")
        self.answer.configure(state="normal")
        self.answer.delete("1.0", "end")
        self.answer.insert("1.0", clean)
        self.answer.configure(state="disabled")

    def set_thinking(self):
        self.set_answer("Thinking...")

    def set_status(self, text):
        self.status.configure(text=text)

    def set_listening(self, on):
        self.listen_btn.configure(
            text="🛑" if on else "🎧", text_color=ACCENT if on else DIM
        )
        self.set_status("Listening" if on else "Ready")

    # ---------- buttons ----------

    def _press_listen(self):
        if self.on_listen:
            self.on_listen()

    def _press_screen(self):
        if self.on_screen:
            self.on_screen()

    def _press_close(self):
        if self.on_close:
            self.on_close()

    # ---------- window moves ----------

    def _start_drag(self, event):
        self._drag_x = event.x
        self._drag_y = event.y

    def _do_drag(self, event):
        x = self.winfo_x() + (event.x - self._drag_x)
        y = self.winfo_y() + (event.y - self._drag_y)
        self.geometry(f"+{x}+{y}")

    def _start_resize(self, event):
        self._resize_y = event.y_root
        self._resize_height = self.winfo_height()

    def _do_resize(self, event):
        height = self._resize_height + (event.y_root - self._resize_y)
        height = max(150, min(height, 620))
        self.geometry(f"{self.winfo_width()}x{height}")

    def raise_now(self):
        """Put the panel back above the other windows."""
        try:
            self.deiconify()
            self.attributes("-topmost", True)
            self.lift()
        except Exception:
            pass
        win32.topmost(self)

    def _hide_from_taskbar(self):
        win32.tool_window(self)
