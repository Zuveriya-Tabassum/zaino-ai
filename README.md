# Zaino AI

A small desktop assistant for calls, interviews and meetings. It sits on top of
your other windows, listens to the sound of the call itself, reads the screen
when you ask, and writes what you can say next. A small float panel shows the
answer over any app.

This is a rebuild of the Parakeet AI clone you sent, with these changes:

- **No time limits.** There is no session cap and no credits. A session runs
  until you close the window.
- **No keys in the code.** Keys live in `config.json` or in environment
  variables. Nothing is hardcoded.
- **Local first.** Ollama on your computer is the first choice. It is free and
  has no limit. Cloud providers are optional.
- **No anti-detection.** The old "Exam Mode" is gone. The window is not hidden
  from screen capture or screen sharing, so anyone who records your screen sees
  it. Use this app only where AI help is allowed.

## What it does

- **Hears the call, not only you:** press 🎧 Listen. Zaino reads the system
  audio (WASAPI loopback), so it hears the other person in Zoom, Meet, Teams,
  Discord or a video. It also hears your own microphone if you set that in
  Settings. With **Auto answer** on, it answers only real questions. With Auto
  answer off, the question goes into the input box and you press Enter.
- **Float panel:** press ◱ Float (or `Ctrl+Shift+O`). A small always-on-top
  panel shows the last question and the answer over your call window. Drag it
  anywhere, pull the ⌟ corner to change its height, press 🎧 to start or stop
  listening, 📸 for the screen. It stays out of the taskbar and Alt-Tab.
  It goes back on top if another app covers it.
- **Your documents:** press 📄 Context and add your resume, the job description
  or your notes (txt, md, csv, pdf). Answers then use your real facts.
- **Model switch:** pick the model in the model menu: local Ollama, Ollama Cloud
  or Gemini. The first model in the menu is the first one it tries.
- **Languages:** choose the microphone language and the answer language in
  Settings.
- **Call notes and transcript:** 📝 Notes writes a summary, key points and next
  steps. 💾 Save writes the whole transcript to a text file.
- **Screen help:** press 📸. It takes a screenshot, then answers from the screen
  (code tasks, multiple choice questions, forms). The main window moves out of
  the picture for a moment, and the float panel stays where it is.
- **Any text:** type a question, or press `Ctrl+Shift+V` to ask about the
  clipboard.
- **Stop anytime:** the ■ button stops the answer.
- **Small and light:** drag it by the top bar, change opacity with
  `Ctrl+Shift+↑/↓`, hide it with `Ctrl+Shift+Z`.
- **Start, pause, end:** the bar under the title has ▶ Start, ⏸ Pause and
  ■ End. Start also starts listening. Pause stops the clock and the sound
  input. Resume goes on from the same time. End closes the session.
- **No time limit:** the clock counts up with no cap and no credits. Paused
  time is not counted.

## Setup

1. Install Python 3.10 or newer from python.org. Tick "Add Python to PATH".
2. Double-click `setup.bat`. It installs the packages and checks for Ollama.
3. For local answers: install [Ollama](https://ollama.com), then run
   `ollama pull llama3.2` in a terminal.
4. Double-click `run.bat` to start. It installs missing packages by itself on
   the first start.

The main window opens on top of your other windows. The float panel opens at
the top right of the screen. If nothing opens, read `zaino-error.log` next to
`main.py`. That file holds the reason.

### Keys (optional)

You only need a key if you want cloud answers.

- Ollama Cloud: make a key at ollama.com. Put it in Settings, or set
  `ZAINO_CLOUD_KEY`.
- Google Gemini: make a key in Google AI Studio. Put it in Settings, or set
  `GEMINI_API_KEY`.

Open Settings with the ⚙ button. The app writes the keys to `config.json` next to
`main.py`. Keep that file private. `config.json` is in `.gitignore`.

## Hotkeys

| Keys | Action |
| --- | --- |
| `Ctrl+Shift+Z` | Show or hide the window |
| `Ctrl+Shift+L` | Start or stop listening |
| `Ctrl+Shift+P` | Pause or resume the session |
| `Ctrl+Shift+O` | Show or hide the float panel |
| `Ctrl+Shift+S` | Screenshot and answer |
| `Ctrl+Shift+V` | Ask about the clipboard text |
| `Ctrl+Shift+N` | Write call notes |
| `Ctrl+Shift+↑` | More opaque |
| `Ctrl+Shift+↓` | Less opaque |

## Files

- `main.py` - the window and all the actions.
- `launcher.py` - starts the app and writes `zaino-error.log` if it fails.
- `zaino/overlay.py` - the floating panel on top of other apps.
- `zaino/audio.py` - system audio and microphone capture, voice detection.
- `zaino/providers.py` - the model calls (local Ollama, Ollama Cloud, Gemini).
- `zaino/voice.py` - microphone fallback and spoken answers.
- `zaino/screen.py` - screenshot and OCR fallback.
- `zaino/config.py` - settings load and save.
- `zaino/text.py` - text cleanup and history.
- `config.json` - your settings and keys. Made on first save.

## Notes

- System audio uses the `soundcard` package, which `setup.bat` installs. If
  pip is too old, run `pip install --upgrade pip` and start `setup.bat` again.
- Windows only: the loopback needs Windows 10 or 11. Nothing else to install
  and no "Stereo Mix" device is needed.
- The microphone fallback needs PyAudio, which `setup.bat` installs. If a wheel
  fails on your machine, install it with `pip install pipwin` then
  `pipwin install pyaudio`.
- Zaino hears everything your speakers play: call sound, videos and also
  notification sounds. Turn off notification sounds during a call to keep the
  transcript clean.
- When Zaino speaks an answer out loud, it ignores its own voice for a moment,
  so it does not answer itself.
- Speech to text uses Google speech by default and needs an internet
  connection. If you install `faster-whisper`, it can transcribe offline with
  no key.
- A first local answer is slow while Ollama loads the model in memory. Later
  answers are faster.
- This app is for help you are allowed to use. Many exams, interviews and
  employers forbid outside help. Follow their rules.
