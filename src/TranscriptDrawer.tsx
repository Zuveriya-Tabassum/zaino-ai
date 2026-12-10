import type { Session } from "./data";
import { sampleTranscript } from "./data";
import { useMemo, useState } from "react";
import { CloseIcon } from "./Icons";

type Props = {
  session: Session;
  onClose: () => void;
  onStart: () => void;
};

type Tab = "Transcript" | "AI Notes" | "Call details";

export default function TranscriptDrawer({ session, onClose, onStart }: Props) {
  const [tab, setTab] = useState<Tab>("Transcript");
  const lines = useMemo(
    () => session.transcript ?? sampleTranscript(session),
    [session],
  );

  return (
    <div className="drawer-layer">
      <button className="drawer-scrim" aria-label="Close" onClick={onClose} />
      <aside className="drawer" role="dialog" aria-label={`${session.title} details`}>
        <header className="drawer-head">
          <div className="drawer-title">
            <span className="eyebrow">Call session</span>
            <h2>{session.title}</h2>
            <p>
              {session.subtitle} · {session.mode} · {session.duration}
            </p>
          </div>
          <button className="icon-btn" onClick={onClose} aria-label="Close panel">
            <CloseIcon size={18} />
          </button>
        </header>

        <div className="segmented drawer-tabs" role="tablist">
          {(["Transcript", "AI Notes", "Call details"] as Tab[]).map((t) => (
            <button
              key={t}
              role="tab"
              aria-selected={tab === t}
              className={tab === t ? "seg-item is-active" : "seg-item"}
              onClick={() => setTab(t)}
            >
              {t}
            </button>
          ))}
        </div>

        <div className="drawer-body">
          {tab === "Transcript" && (
            <>
              {lines.length === 0 ? (
                <p className="muted">This session has no transcript yet.</p>
              ) : (
                <ul className="transcript">
                  {lines.map((line, i) => (
                    <li key={i} className={line.speaker === "You" ? "line me" : "line"}>
                      <div className="line-meta">
                        <span>{line.speaker}</span>
                        <span className="mono">{line.time}</span>
                      </div>
                      <p>{line.text}</p>
                    </li>
                  ))}
                </ul>
              )}
            </>
          )}

          {tab === "AI Notes" && (
            <div className="notes">
              <h3>Summary</h3>
              <p>
                The call was about <strong>{session.title}</strong> ({session.subtitle}).
                They want a clear plan and dates, and asked to move before the end of the
                week.
              </p>
              <h3>Key points</h3>
              <ul>
                <li>Owners are confirmed on their side.</li>
                <li>They need a written plan with dates.</li>
                <li>Ops lead must be copied on the plan.</li>
              </ul>
              <h3>Next steps</h3>
              <p>Send a short plan with owners and dates by tomorrow.</p>
            </div>
          )}

          {tab === "Call details" && (
            <dl className="details">
              <div>
                <dt>Mode</dt>
                <dd>{session.mode}</dd>
              </div>
              <div>
                <dt>Duration</dt>
                <dd>{session.duration}</dd>
              </div>
              <div>
                <dt>Created</dt>
                <dd>{session.created}</dd>
              </div>
              <div>
                <dt>Save transcript</dt>
                <dd>{session.saveTranscript ? "On" : "Off"}</dd>
              </div>
              <div>
                <dt>State</dt>
                <dd>{session.state}</dd>
              </div>
              <div>
                <dt>Limit</dt>
                <dd>None</dd>
              </div>
            </dl>
          )}
        </div>

        <footer className="drawer-foot">
          <button className="btn ghost" onClick={onClose}>
            Close
          </button>
          {session.state !== "Ended" && (
            <button className="btn primary" onClick={onStart}>
              {session.state === "Live" ? "Join session" : "Start session"}
            </button>
          )}
        </footer>
      </aside>
    </div>
  );
}
