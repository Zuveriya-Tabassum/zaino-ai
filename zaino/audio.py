"""Listen to the call itself: the sound that leaves your speakers.

Zaino reads the audio from the system (loopback), so it hears the other
person in Zoom, Meet, Teams, Discord, a video or any other app. You can
also set it to your microphone.

Windows: WASAPI loopback through the SoundCard package.
"""

import os
import re
import tempfile
import threading
import time

import numpy as np

try:
    import soundcard as sc
except Exception:  # package missing
    sc = None

try:
    import speech_recognition as sr
except Exception:
    sr = None

RATE = 16000
FRAME = 480  # 30 ms at 16 kHz
BLOCK_SECONDS = 0.03


def input_devices():
    """Names of the sound devices Zaino can listen to."""
    if sc is None:
        return []
    try:
        return [mic.name for mic in sc.all_microphones(include_loopback=True)]
    except Exception:
        return []


def _resample(samples, src_rate, dst_rate):
    if src_rate == dst_rate or samples.size < 2:
        return samples
    count = int(round(samples.size * dst_rate / src_rate))
    if count < 2:
        return samples
    x_old = np.linspace(0.0, 1.0, samples.size, endpoint=False)
    x_new = np.linspace(0.0, 1.0, count, endpoint=False)
    return np.interp(x_new, x_old, samples).astype("float32")


class AudioListener:
    """Reads system audio or the microphone and sends text back."""

    def __init__(self, config, on_text):
        self.config = config or {}
        self.on_text = on_text
        self.listening = False
        self.status = "ready"
        self.level = 0.0
        self.device_name = ""
        self._thread = None
        self._whisper = None
        self._last_text = ""
        self._ignore_until = 0.0

    # ---------- devices ----------

    def _loopback(self):
        try:
            speaker = sc.default_speaker()
        except Exception:
            speaker = None
        if speaker is not None:
            try:
                device = sc.get_microphone(speaker.name, include_loopback=True)
            except Exception:
                device = None
            if device is not None:
                return device
        try:
            for mic in sc.all_microphones(include_loopback=True):
                if "loopback" in mic.name.lower():
                    return mic
        except Exception:
            pass
        raise RuntimeError("no loopback device found")

    def _device(self):
        wanted = str(self.config.get("device", "") or "").strip()
        if wanted:
            try:
                device = sc.get_microphone(wanted, include_loopback=True)
            except Exception:
                device = None
            if device is not None:
                return device
        if str(self.config.get("source", "system")).lower() == "microphone":
            return sc.default_microphone()
        return self._loopback()

    # ---------- public ----------

    def start(self):
        if self.listening:
            return True
        if sc is None:
            self.status = "soundcard is not installed: pip install soundcard"
            return False
        if sr is None:
            self.status = "speechrecognition is not installed"
            return False

        try:
            device = self._device()
        except Exception as error:
            self.status = f"no audio device: {error}"
            return False

        self.device_name = getattr(device, "name", "")
        self.listening = True
        self._last_text = ""
        self._thread = threading.Thread(target=self._loop, args=(device,), daemon=True)
        self._thread.start()
        return True

    def stop(self):
        self.listening = False

    def pause_for(self, seconds):
        """Ignore the sound for a while, e.g. while Zaino speaks out loud."""
        self._ignore_until = time.time() + max(float(seconds), 0.0)

    # ---------- capture ----------

    def _loop(self, device):
        threshold = float(self.config.get("energy_threshold", 0.006))
        silence_limit = float(self.config.get("silence_seconds", 0.9))
        language = self.config.get("language", "en-US")

        try:
            recorder_factory = device.recorder
            rate = RATE
            chunk = FRAME
            try:
                context = recorder_factory(samplerate=RATE, channels=1, blocksize=FRAME)
            except Exception:
                rate = 48000
                chunk = int(rate * BLOCK_SECONDS)
                context = recorder_factory(channels=1, blocksize=chunk)
        except Exception as error:
            self.status = f"cannot open system audio: {error}"
            self.listening = False
            return

        frames = []
        speaking = False
        silence_time = 0.0
        try:
            with context as recorder:
                while self.listening:
                    try:
                        block = recorder.record(numframes=chunk)
                    except Exception:
                        time.sleep(0.05)
                        continue
                    if block is None or len(block) == 0:
                        continue

                    mono = np.asarray(block, dtype="float32").reshape(-1)
                    if rate != RATE:
                        mono = _resample(mono, rate, RATE)

                    self.level = float(np.sqrt(np.mean(mono * mono)))
                    loud = self.level >= threshold

                    if loud:
                        if not speaking:
                            speaking = True
                            frames = []
                        silence_time = 0.0
                        frames.append(mono)
                    elif speaking:
                        silence_time += len(mono) / RATE
                        frames.append(mono)
                        if silence_time >= silence_limit:
                            self._finish(frames, language)
                            frames, speaking = [], False
                            self.level = 0.0

                    if speaking and len(frames) * BLOCK_SECONDS >= 15:
                        self._finish(frames, language)
                        frames, speaking = [], False
        except Exception as error:
            self.status = f"listening stopped: {error}"
        finally:
            self.listening = False
            self.level = 0.0

    def _finish(self, frames, language):
        if not frames:
            return
        audio = np.clip(np.concatenate(frames), -1.0, 1.0)
        if audio.size / RATE < 0.4:
            return
        if time.time() < self._ignore_until:
            return

        pcm = (audio * 32767).astype(np.int16).tobytes()
        data = sr.AudioData(pcm, RATE, 2)
        text = self._transcribe(data, language)
        text = re.sub(r"\s+", " ", text).strip()
        if not text or text == self._last_text:
            return
        self._last_text = text
        self.on_text(text)

    # ---------- speech to text ----------

    def _transcribe(self, audio, language):
        mode = self.config.get("transcribe", "auto")
        if mode in ("auto", "whisper"):
            text = self._transcribe_whisper(audio, language)
            if text:
                return text
        if mode == "whisper":
            return ""
        try:
            return sr.Recognizer().recognize_google(audio, language=language)
        except Exception:
            return ""

    def _transcribe_whisper(self, audio, language):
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
            code = (language or "en-US").split("-")[0]
            segments, _ = self._whisper.transcribe(path, language=code)
            return " ".join(segment.text for segment in segments)
        except Exception:
            return ""
        finally:
            if path and os.path.exists(path):
                try:
                    os.remove(path)
                except OSError:
                    pass
