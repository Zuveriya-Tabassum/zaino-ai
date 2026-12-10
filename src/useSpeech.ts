import { useCallback, useEffect, useRef, useState } from "react";

type Speech = {
  supported: boolean;
  listening: boolean;
  interim: string;
  error: string | null;
  start: () => void;
  stop: () => void;
  clearError: () => void;
};

export function useSpeech(language: string, onFinal: (text: string) => void): Speech {
  const [listening, setListening] = useState(false);
  const [interim, setInterim] = useState("");
  const [error, setError] = useState<string | null>(null);
  const recRef = useRef<any>(null);
  const wantRef = useRef(false);
  const finalRef = useRef(onFinal);
  finalRef.current = onFinal;

  const SpeechRecognition =
    typeof window !== "undefined"
      ? (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition
      : undefined;
  const supported = Boolean(SpeechRecognition);

  const start = useCallback(() => {
    if (!SpeechRecognition) {
      setError("This browser has no speech recognition. Use Chrome or Edge.");
      return;
    }
    if (recRef.current) return;
    const rec = new SpeechRecognition();
    rec.lang = language;
    rec.continuous = true;
    rec.interimResults = true;
    rec.maxAlternatives = 1;

    rec.onresult = (event: any) => {
      let pending = "";
      for (let i = event.resultIndex; i < event.results.length; i += 1) {
        const result = event.results[i];
        const text = String(result[0].transcript ?? "").trim();
        if (!text) continue;
        if (result.isFinal) finalRef.current(text);
        else pending += `${text} `;
      }
      setInterim(pending.trim());
    };

    rec.onerror = (event: any) => {
      if (event.error === "no-speech" || event.error === "aborted") return;
      if (event.error === "not-allowed" || event.error === "service-not-allowed") {
        setError("The microphone is blocked. Allow it in the browser, then start again.");
        wantRef.current = false;
      } else if (event.error === "network") {
        setError("Speech recognition needs a network connection in this browser.");
      } else {
        setError(`Speech recognition error: ${event.error}`);
      }
    };

    rec.onend = () => {
      recRef.current = null;
      setInterim("");
      if (wantRef.current) {
        // Chrome stops on silence; start again so a call can run for hours.
        setTimeout(() => {
          if (wantRef.current) start();
        }, 250);
      } else {
        setListening(false);
      }
    };

    recRef.current = rec;
    wantRef.current = true;
    try {
      rec.start();
      setListening(true);
      setError(null);
    } catch {
      recRef.current = null;
    }
  }, [SpeechRecognition, language]);

  const stop = useCallback(() => {
    wantRef.current = false;
    setInterim("");
    setListening(false);
    try {
      recRef.current?.stop();
    } catch {
      /* already stopped */
    }
    recRef.current = null;
  }, []);

  useEffect(
    () => () => {
      wantRef.current = false;
      try {
        recRef.current?.abort();
      } catch {
        /* ignore */
      }
      recRef.current = null;
    },
    [],
  );

  return {
    supported,
    listening,
    interim,
    error,
    start,
    stop,
    clearError: () => setError(null),
  };
}
