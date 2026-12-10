import { useCallback, useEffect, useRef, useState } from "react";
import type { Line, Session } from "./data";
import { clockText, secondsToText } from "./data";
import type { Settings } from "./settings";
import { useSpeech } from "./useSpeech";
import { PlusIcon } from "./Icons";

type Props = {
  session: Session;
  settings: Settings;
  onBack: (durationSeconds: number, lines: Line[]) => void;
  onEnd: (durationSeconds: number, lines: Line[]) => void;
  onOpenSettings: () => void;
};

const questionStart =
  /^(what|how|why|when|where|who|which|can|could|would|should|do|does|did|are|is|was|were|have|has|tell me|walk me|describe|explain|give me|let'?s talk about)\b/i;

function looksLikeQuestion(text: string) {
  const clean = text.trim();
  if (clean.length < 8) return false;
  return clean.includes("?") || questionStart.test(clean);
}

type DocumentPiPApi = {
  requestWindow: (options?: { width?: number; height?: number }) => Promise<Window>;
};

const FLOAT_CSS = `
  :root { color-scheme: dark; }
  html, body { margin: 0; height: 100%; }
  body { font-family: "Segoe UI", system-ui, sans-serif; background: #17161d; color: #eceaf2; }
  .wrap { display: flex; flex-direction: column; height: 100vh; }
  header { display: flex; align-items: center; gap: 8px; padding: 10px 12px; background: #100f15; border-bottom: 1px solid #2a2836; }
  .mark { color: #8b5cf6; font-weight: 700; font-size: 13px; }
  .status { margin-left: auto; font-size: 11px; color: #9a96a8; }
  .q { margin: 0; padding: 10px 12px 0; font-size: 11px; color: #9a96a8; }
  .a { flex: 1; overflow: auto; padding: 6px 12px 12px; font-size: 14px; line-height: 1.45; white-space: pre-wrap; }
  .a.empty { color: #6c6879; }
  footer { display: flex; gap: 8px; padding: 8px 12px; border-top: 1px solid #2a2836; }
  button { font: inherit; font-size: 12px; padding: 5px 10px; border-radius: 6px; border: 1px solid #2a2836; background: #211f2c; color: #eceaf2; cursor: pointer; }
  button:hover { background: #2a2836; }
`;

/** A small always-on-top window that shows the answer over other apps. */
function useFloatWindow() {
  const winRef = useRef<Window | null>(null);
  const [floating, setFloating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const close = useCallback(() => {
    winRef.current?.close();
    winRef.current = null;
    setFloating(false);
  }, []);

  const toggle = useCallback(async () => {
    if (winRef.current) {
      close();
      return;
    }
    const api = (
      window as unknown as { documentPictureInPicture?: DocumentPiPApi }
    ).documentPictureInPicture;
    if (!api?.requestWindow) {
      setError("This browser cannot float the panel. Use Chrome or Edge 116 or newer.");
      return;
    }
    try {
      const pip = await api.requestWindow({ width: 400, height: 300 });
      winRef.current = pip;
      setError(null);
      setFloating(true);
      pip.addEventListener("pagehide", () => {
        winRef.current = null;
        setFloating(false);
      });
    } catch {
      setError("Could not open the float window.");
    }
  }, [close]);

  return { floating, error, toggle, close, winRef };
}

export default function LiveSession({
  session,
  settings,
  onBack,
  onEnd,
  onOpenSettings,
}: Props) {
  const [lines, setLines] = useState<Line[]>(session.transcript ?? []);
  const [seconds, setSeconds] = useState(session.durationSeconds ?? 0);
  const [autoAnswer, setAutoAnswer] = useState(true);
  const [answer, setAnswer] = useState("");
  const [asking, setAsking] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [typed, setTyped] = useState("");
  const [copied, setCopied] = useState(false);
  const float = useFloatWindow();
  const floatNodes = useRef<{
    question: HTMLElement;
    answer: HTMLElement;
    status: HTMLElement;
  } | null>(null);

  const linesRef = useRef<Line[]>(lines);
  const autoRef = useRef(autoAnswer);
  const settingsRef = useRef(settings);
  const askingRef = useRef(false);
  const lastAskedRef = useRef("");

  linesRef.current = lines;
  autoRef.current = autoAnswer;
  settingsRef.current = settings;

  useEffect(() => {
    const id = window.setInterval(() => setSeconds((s) => s + 1), 1000);
    return () => window.clearInterval(id);
  }, []);

  async function generate(question: string) {
    const s = settingsRef.current;
    if (askingRef.current) return;
    if (!s.apiKey && !/localhost|127\.0\.0\.1/.test(s.baseUrl)) {
      setError("Add your API key in Settings. It is free to keep, and no credits are counted.");
      setAsking(false);
      return;
    }

    askingRef.current = true;
    lastAskedRef.current = question;
    setAsking(true);
    setAnswer("");
    setError(null);

    const context = linesRef.current
      .slice(-14)
      .map((l) => `${l.speaker}: ${l.text}`)
      .join("\n");

    const prompt = [
      `Call: ${session.title}${session.subtitle ? ` (${session.subtitle})` : ""}.`,
      context ? `Transcript so far:\n${context}` : "The call has just started.",
      `They said: ${question}`,
      "Write what I should say next. Short and natural, ready to say out loud.",
    ].join("\n\n");

    try {
      const res = await fetch(`${s.baseUrl.replace(/\/+$/, "")}/chat/completions`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${s.apiKey || "local"}`,
        },
        body: JSON.stringify({
          model: s.model,
          stream: true,
          temperature: 0.6,
          messages: [
            { role: "system", content: s.instructions },
            { role: "user", content: prompt },
          ],
        }),
      });

      if (!res.ok || !res.body) {
        const body = await res.text();
        throw new Error(`Request failed (${res.status}). ${body.slice(0, 180)}`);
      }

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      let acc = "";

      for (;;) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const chunks = buffer.split("\n\n");
        buffer = chunks.pop() ?? "";
        for (const chunk of chunks) {
          const dataLine = chunk
            .split("\n")
            .map((l) => l.trim())
            .find((l) => l.startsWith("data:"));
          if (!dataLine) continue;
          const payload = dataLine.slice(5).trim();
          if (!payload || payload === "[DONE]") continue;
          try {
            const json = JSON.parse(payload);
            const delta: string = json.choices?.[0]?.delta?.content ?? "";
            if (delta) {
              acc += delta;
              setAnswer(acc);
            }
          } catch {
            /* keep partial lines */
          }
        }
      }

      if (!acc.trim()) {
        setError("The model sent no text. Check the model name in Settings.");
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "The request failed. Check Settings.");
    } finally {
      askingRef.current = false;
      setAsking(false);
    }
  }

  const speech = useSpeech(settings.language, (text) => {
    const line: Line = { speaker: "Them", time: clockText(seconds), text };
    setLines((prev) => [...prev, line]);
    if (autoRef.current && looksLikeQuestion(text)) {
      void generate(text);
    }
  });

  function sendTyped(e: React.FormEvent) {
    e.preventDefault();
    const q = typed.trim();
    if (!q) return;
    setLines((prev) => [...prev, { speaker: "Them", time: clockText(seconds), text: q }]);
    setTyped("");
    void generate(q);
  }

  async function copyAnswer() {
    if (!answer) return;
    try {
      await navigator.clipboard.writeText(answer);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1400);
    } catch {
      setError("Could not copy. Select the text and copy it by hand.");
    }
  }

  const lastQuestion = [...lines].reverse().find((l) => looksLikeQuestion(l.text))?.text ?? "";

  // Build the float window once, then only change the text in it.
  useEffect(() => {
    const pip = float.winRef.current;
    if (!float.floating || !pip) return;
    const doc = pip.document;
    doc.title = "Zaino";
    doc.head.innerHTML = "";
    const style = doc.createElement("style");
    style.textContent = FLOAT_CSS;
    doc.head.appendChild(style);
    doc.body.innerHTML = "";

    const wrap = doc.createElement("div");
    wrap.className = "wrap";

    const header = doc.createElement("header");
    const mark = doc.createElement("span");
    mark.className = "mark";
    mark.textContent = "◈ Zaino";
    const status = doc.createElement("span");
    status.className = "status";
    header.append(mark, status);

    const question = doc.createElement("p");
    question.className = "q";

    const answerBox = doc.createElement("div");
    answerBox.className = "a empty";

    const footer = doc.createElement("footer");
    const copy = doc.createElement("button");
    copy.textContent = "Copy";
    copy.addEventListener("click", () => {
      void navigator.clipboard
        ?.writeText(answerBox.textContent ?? "")
        .catch(() => {});
    });
    const closeBtn = doc.createElement("button");
    closeBtn.textContent = "Close";
    closeBtn.addEventListener("click", float.close);
    footer.append(copy, closeBtn);

    wrap.append(header, question, answerBox, footer);
    doc.body.appendChild(wrap);

    floatNodes.current = { question, answer: answerBox, status };
    return () => {
      floatNodes.current = null;
    };
  }, [float.floating, float.close, float.winRef]);

  useEffect(() => {
    const nodes = floatNodes.current;
    if (!nodes) return;
    nodes.status.textContent = speech.listening ? "Listening" : "Paused";
    nodes.question.textContent = lastQuestion || "Hear a question, or press Answer.";
    nodes.answer.textContent =
      answer || (asking ? "Writing an answer…" : "The answer shows here.");
    nodes.answer.classList.toggle("empty", !answer);
  }, [float.floating, answer, asking, lastQuestion, speech.listening]);

  useEffect(() => () => float.close(), [float.close]);

  return (
    <div className="live-view">
      <header className="live-head">
        <button className="btn quiet sm" onClick={() => onBack(seconds, lines)}>
          ← Call Sessions
        </button>
        <div className="live-title">
          <h1>{session.title}</h1>
          <p className="muted">{session.subtitle}</p>
        </div>
        <div className="live-meta">
          <span className="timer">{clockText(seconds)}</span>
          <span className="pill">{speech.listening ? "Listening" : "Paused"}</span>
          <span className="pill soft">No time limit</span>
        </div>
      </header>

      <div className="live-grid">
        <section className="panel">
          <div className="panel-head">
            <div>
              <h2>Live transcript</h2>
              <p className="muted small">What the call hears, in order.</p>
            </div>
            <button
              className="btn quiet sm"
              onClick={() => setLines([])}
              disabled={lines.length === 0}
            >
              Clear
            </button>
          </div>

          <div className="transcript-live">
            {lines.length === 0 && !speech.interim && (
              <div className="live-empty">
                <p>Press Start listening. Speak, or play the call on your speakers.</p>
                <p className="muted small">
                  Speech uses the browser engine. It needs Chrome or Edge and a network
                  connection.
                </p>
              </div>
            )}

            {lines.map((line, i) => (
              <div key={i} className="bubble">
                <div className="bubble-meta">
                  <span>{line.speaker}</span>
                  <span className="mono">{line.time}</span>
                </div>
                <p>{line.text}</p>
              </div>
            ))}

            {speech.interim && (
              <div className="bubble interim">
                <div className="bubble-meta">
                  <span>Listening</span>
                </div>
                <p>{speech.interim}</p>
              </div>
            )}
          </div>

          <div className="mic-row">
            <button
              className={speech.listening ? "btn dark" : "btn primary"}
              onClick={speech.listening ? speech.stop : speech.start}
            >
              {speech.listening ? "Stop listening" : "Start listening"}
            </button>

            <label className="auto">
              <span className="switch">
                <input
                  type="checkbox"
                  checked={autoAnswer}
                  onChange={(e) => setAutoAnswer(e.target.checked)}
                  aria-label="Auto answer"
                />
                <span className="switch-track" />
              </span>
              Auto answer
            </label>

            <span className="muted small">{settings.language}</span>
            <button className="btn quiet sm push" onClick={onOpenSettings}>
              Settings
            </button>
          </div>

          {(speech.error || (!speech.supported && speech.error === null)) && (
            <p className="notice">
              {speech.error ?? "This browser has no speech recognition. Use Chrome or Edge."}
            </p>
          )}
        </section>

        <aside className="panel answer-panel">
          <div className="panel-head">
            <div>
              <h2>What to say</h2>
              <p className="muted small">A draft answer you can say in your own words.</p>
            </div>
            <button className="btn quiet sm" onClick={copyAnswer} disabled={!answer}>
              {copied ? "Copied" : "Copy"}
            </button>
          </div>

          <div className="answer-body">
            {answer ? (
              <p className="answer-text">{answer}</p>
            ) : asking ? (
              <p className="muted">Writing an answer…</p>
            ) : (
              <p className="muted">
                The answer shows here when it hears a question, or when you press Answer.
              </p>
            )}
            {asking && answer && <span className="caret" />}
          </div>

          {(error || float.error) && (
            <p className="notice">{error ?? float.error}</p>
          )}

          <form className="ask-row" onSubmit={sendTyped}>
            <input
              value={typed}
              onChange={(e) => setTyped(e.target.value)}
              placeholder="Or type a question…"
              aria-label="Type a question"
            />
            <button className="btn ghost sm" type="submit" disabled={!typed.trim()}>
              Send
            </button>
          </form>

          <div className="answer-actions">
            <button
              className="btn primary"
              onClick={() => void generate(lastQuestion || "Please summarize the call so far.")}
              disabled={asking}
            >
              <PlusIcon size={14} /> {asking ? "Answering…" : "Answer"}
            </button>
            <button className="btn ghost" onClick={() => setAnswer("")} disabled={!answer}>
              Clear
            </button>
            <button className="btn ghost" onClick={() => void float.toggle()}>
              {float.floating ? "Close float" : "◱ Float"}
            </button>
          </div>
        </aside>
      </div>

      <footer className="live-foot">
        <span className="muted">
          Runs until you end it. No credits, no timer limit. Session time:{" "}
          {secondsToText(seconds)}.
        </span>
        <button className="btn danger" onClick={() => onEnd(seconds, lines)}>
          End session
        </button>
      </footer>
    </div>
  );
}
