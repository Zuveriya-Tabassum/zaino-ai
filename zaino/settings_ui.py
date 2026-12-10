"""The Settings window of Zaino AI.

Kept apart from main.py so the main window file stays shorter.
`open_settings(app)` gets the running app and changes its settings.
"""

import customtkinter as ctk

from zaino import config as zconfig

BG_MAIN = "#14131A"
BG_AI = "#1B1A24"
BG_INPUT = "#211F2C"
BG_USER = "#1F1E2A"
ACCENT = "#8B5CF6"
ACCENT_HOVER = "#7C3AED"
TEXT_PRIMARY = "#EDEBF2"
TEXT_SECONDARY = "#9A96A8"
TEXT_DIM = "#6C6879"
BORDER = "#2A2836"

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


def open_settings(app):
    """Open the settings window for the running Zaino app."""
    data = app.config_data

    window = ctk.CTkToplevel(app)
    window.title("Zaino AI settings")
    window.geometry("520x600+520+80")
    window.attributes("-topmost", True)
    window.configure(fg_color=BG_MAIN)

    ctk.CTkLabel(
        window,
        text="Settings",
        font=("Segoe UI", 18, "bold"),
        text_color=TEXT_PRIMARY,
    ).pack(anchor="w", padx=20, pady=(18, 2))
    ctk.CTkLabel(
        window,
        text="Keys are kept in config.json on this computer.",
        font=("Segoe UI", 11),
        text_color=TEXT_DIM,
    ).pack(anchor="w", padx=20, pady=(0, 10))

    form = ctk.CTkScrollableFrame(window, fg_color=BG_AI, corner_radius=12)
    form.pack(fill="both", expand=True, padx=16)
    form.grid_columnconfigure(1, weight=1)

    entries = {}
    rows = [
        ("local_url", "Ollama URL", data["local"].get("base_url", "")),
        ("local_model", "Local model", data["local"].get("model", "")),
        ("cloud_model", "Cloud model", data["cloud"].get("model", "")),
        ("cloud_key", "Cloud key", data["cloud"].get("api_key", "")),
        ("gemini_key", "Gemini key", data["gemini"].get("api_key", "")),
    ]

    for index, (key, label, value) in enumerate(rows):
        ctk.CTkLabel(
            form,
            text=label,
            font=("Segoe UI", 11),
            text_color=TEXT_SECONDARY,
        ).grid(row=index, column=0, padx=(14, 8), pady=7, sticky="w")

        entry = ctk.CTkEntry(
            form,
            font=("Segoe UI", 12),
            fg_color=BG_INPUT,
            border_color=BORDER,
            text_color=TEXT_PRIMARY,
            show="•" if key.endswith("_key") else "",
        )
        entry.insert(0, value or "")
        entry.grid(row=index, column=1, padx=(0, 14), pady=7, sticky="ew")
        entries[key] = entry

    row_number = len(rows)

    ctk.CTkLabel(
        form,
        text="Microphone language",
        font=("Segoe UI", 11),
        text_color=TEXT_SECONDARY,
    ).grid(row=row_number, column=0, padx=(14, 8), pady=7, sticky="w")

    speech_labels = list(SPEECH_LANGUAGES.keys())
    current_code = data.get("voice", {}).get("language", "en-US")
    current_label = next(
        (name for name, code in SPEECH_LANGUAGES.items() if code == current_code),
        "English (US)",
    )
    speech_menu = ctk.CTkOptionMenu(
        form,
        values=speech_labels,
        font=("Segoe UI", 12),
        fg_color=BG_INPUT,
        button_color=BG_USER,
        button_hover_color=BORDER,
        text_color=TEXT_PRIMARY,
        dropdown_fg_color=BG_INPUT,
        dropdown_text_color=TEXT_PRIMARY,
    )
    speech_menu.set(current_label)
    speech_menu.grid(row=row_number, column=1, padx=(0, 14), pady=7, sticky="ew")
    row_number += 1

    ctk.CTkLabel(
        form,
        text="Answer language",
        font=("Segoe UI", 11),
        text_color=TEXT_SECONDARY,
    ).grid(row=row_number, column=0, padx=(14, 8), pady=7, sticky="w")

    answer_menu = ctk.CTkOptionMenu(
        form,
        values=ANSWER_LANGUAGES,
        font=("Segoe UI", 12),
        fg_color=BG_INPUT,
        button_color=BG_USER,
        button_hover_color=BORDER,
        text_color=TEXT_PRIMARY,
        dropdown_fg_color=BG_INPUT,
        dropdown_text_color=TEXT_PRIMARY,
    )
    answer_menu.set(data.get("assistant", {}).get("answer_language", "English"))
    answer_menu.grid(row=row_number, column=1, padx=(0, 14), pady=7, sticky="ew")
    row_number += 1

    ctk.CTkLabel(
        form,
        text="Listening to",
        font=("Segoe UI", 11),
        text_color=TEXT_SECONDARY,
    ).grid(row=row_number, column=0, padx=(14, 8), pady=7, sticky="w")

    source_menu = ctk.CTkOptionMenu(
        form,
        values=["System audio", "Microphone"],
        font=("Segoe UI", 12),
        fg_color=BG_INPUT,
        button_color=BG_USER,
        button_hover_color=BORDER,
        text_color=TEXT_PRIMARY,
        dropdown_fg_color=BG_INPUT,
        dropdown_text_color=TEXT_PRIMARY,
    )
    source_menu.set("Microphone" if app._listen_source() == "microphone" else "System audio")
    source_menu.grid(row=row_number, column=1, padx=(0, 14), pady=7, sticky="ew")
    row_number += 1

    ctk.CTkLabel(
        form,
        text="Sound device",
        font=("Segoe UI", 11),
        text_color=TEXT_SECONDARY,
    ).grid(row=row_number, column=0, padx=(14, 8), pady=7, sticky="w")

    device_entry = ctk.CTkEntry(
        form,
        font=("Segoe UI", 12),
        fg_color=BG_INPUT,
        border_color=BORDER,
        text_color=TEXT_PRIMARY,
        placeholder_text="empty = default device",
    )
    device_entry.insert(0, data.get("voice", {}).get("device", ""))
    device_entry.grid(row=row_number, column=1, padx=(0, 14), pady=7, sticky="ew")
    row_number += 1

    ctk.CTkLabel(
        form,
        text=(
            "System audio hears the other person in Zoom, Meet, Teams or a "
            "video. Local Ollama needs no key. Leave the cloud keys empty to "
            "use only the model on your computer."
        ),
        font=("Segoe UI", 10),
        text_color=TEXT_DIM,
        wraplength=420,
        justify="left",
    ).grid(
        row=row_number,
        column=0,
        columnspan=2,
        padx=14,
        pady=(6, 12),
        sticky="w",
    )

    def save():
        data["local"]["base_url"] = entries["local_url"].get().strip()
        data["local"]["model"] = entries["local_model"].get().strip() or "llama3.2"
        data["cloud"]["model"] = entries["cloud_model"].get().strip() or "gpt-oss:120b"
        data["cloud"]["api_key"] = entries["cloud_key"].get().strip()
        data["gemini"]["api_key"] = entries["gemini_key"].get().strip()
        data["voice"]["language"] = SPEECH_LANGUAGES.get(speech_menu.get(), "en-US")
        data.setdefault("assistant", {})["answer_language"] = answer_menu.get()
        data.setdefault("voice", {})["source"] = (
            "microphone" if source_menu.get() == "Microphone" else "system"
        )
        data["voice"]["device"] = device_entry.get().strip()
        app.listener.config = data["voice"]
        zconfig.save(data)
        app._set_model_values(app._model_values())
        app.status.configure(text="Settings saved")
        window.destroy()

    buttons = ctk.CTkFrame(window, fg_color="transparent")
    buttons.pack(fill="x", padx=16, pady=12)
    ctk.CTkButton(
        buttons,
        text="Cancel",
        width=90,
        fg_color="transparent",
        border_width=1,
        border_color=BORDER,
        text_color=TEXT_SECONDARY,
        command=window.destroy,
    ).pack(side="right", padx=(8, 0))
    ctk.CTkButton(
        buttons,
        text="Save",
        width=90,
        fg_color=ACCENT,
        hover_color=ACCENT_HOVER,
        command=save,
    ).pack(side="right")
