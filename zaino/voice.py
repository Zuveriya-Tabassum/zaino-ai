"""Microphone transcription and offline speech output for Zaino AI."""

import os
import queue
import re
import tempfile
import threading

try:
    import speech_recognition as sr
except Exception:  # package missing
    sr = None

try:
    import pyttsx3
except Exception:
    pyttsx3 = None


class VoiceEngine:
    def __init__(self, config, on_text):
        self.config = config or {}
        self.on_text = on_text
        self.listening = False
        self.status = "ready"
        self._thread = None
        self._recognizer = None
        self._whisper = None
        self._speech_queue = queue.Queue()
        self._speaker = None
        self._speaker_thread = None

        if sr is None:
            self.status = "speechrecognition is not installed"
            return
        try:
            self._recognizer = sr.Recognizer()
            self._recognizer.energy_threshold = 300
            self._recognizer.dynamic_energy_threshold = True
        except Exception as error:
            self.status = f"microphone setup failed: {error}"

    # ---------- listening ----------

    def start(self):
        if self._recognizer is None or self.listening:
            return False
        self.listening = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        return True

    def stop(self):
        self.listening = False

    def _loop(self):
        language = self.config.get("language", "en-US")
        try:
            with sr.Microphone() as source:
                self._recognizer.adjust_for_ambient_noise(source, duration=0.5)
                while self.listening:
                    try:
                        audio = self._recognizer.listen(
                            source, timeout=2, phrase_time_limit=10
                        )
                    except sr.WaitTimeoutError:
                        continue
                    except Exception:
                        continue

                    text = self._transcribe(audio, language)
                    if text:
                        self.on_text(text)
        except Exception as error:
            self.status = f"microphone unavailable: {error}"
        finally:
            self.listening = False

    def _transcribe(self, audio, language):
        mode = self.config.get("transcribe", "auto")
        if mode in ("auto", "whisper"):
            text = self._transcribe_whisper(audio)
            if text:
                return text
        if mode == "whisper":
            return ""
        try:
            text = self._recognizer.recognize_google(audio, language=language)
            return re.sub(r"\s+", " ", text).strip()
        except Exception:
            return ""

    def _transcribe_whisper(self, audio):
        if self._whisper is None:
            try:
                from faster_whisper import WhisperModel

                self._whisper = WhisperModel("tiny", device="cpu", compute_type="int8")
            except Exception:
                self._whisper = False
                return ""

        if self._whisper is False:
            return ""

        path = None
        try:
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as handle:
                handle.write(audio.get_wav_data())
                path = handle.name
            segments, _ = self._whisper.transcribe(path, language="en")
            return re.sub(r"\s+", " ", " ".join(s.text for s in segments)).strip()
        except Exception:
            return ""
        finally:
            if path and os.path.exists(path):
                try:
                    os.remove(path)
                except OSError:
                    pass

    # ---------- speaking ----------

    def speak(self, text):
        if not text or pyttsx3 is None:
            return
        if self.config.get("speak_answers", True) is False:
            return
        self._speech_queue.put(text)
        if self._speaker_thread and self._speaker_thread.is_alive():
            return
        self._speaker_thread = threading.Thread(target=self._speak_worker, daemon=True)
        self._speaker_thread.start()

    def _speak_worker(self):
        try:
            if self._speaker is None:
                self._speaker = pyttsx3.init()
                self._speaker.setProperty("rate", 175)
            while not self._speech_queue.empty():
                line = self._speech_queue.get()
                self._speaker.say(line)
                self._speaker.runAndWait()
        except Exception:
            self._speaker = None
