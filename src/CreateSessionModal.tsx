import { useState } from "react";
import type { SessionMode } from "./data";
import { CloseIcon } from "./Icons";

type Props = {
  onClose: () => void;
  onCreate: (data: { title: string; subtitle: string; mode: SessionMode; instructions: string }) => void;
};

export default function CreateSessionModal({ onClose, onCreate }: Props) {
  const [title, setTitle] = useState("");
  const [subtitle, setSubtitle] = useState("");
  const [mode, setMode] = useState<SessionMode>("Regular");
  const [instructions, setInstructions] = useState("");

  const canSave = title.trim().length > 0;

  function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!canSave) return;
    onCreate({
      title: title.trim(),
      subtitle: subtitle.trim() || "No context added",
      mode,
      instructions,
    });
  }

  return (
    <div className="modal-layer">
      <button className="drawer-scrim" aria-label="Close" onClick={onClose} />
      <form className="modal" onSubmit={submit} aria-label="Create session">
        <header className="modal-head">
          <div>
            <h2>Create session</h2>
            <p>Give the assistant context before the call starts.</p>
          </div>
          <button type="button" className="icon-btn" onClick={onClose} aria-label="Close">
            <CloseIcon size={18} />
          </button>
        </header>

        <div className="modal-body">
          <label className="field">
            <span>Session name</span>
            <input
              autoFocus
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g. Discovery Call"
            />
          </label>

          <label className="field">
            <span>What is the call about?</span>
            <input
              value={subtitle}
              onChange={(e) => setSubtitle(e.target.value)}
              placeholder="e.g. New inbound lead"
            />
          </label>

          <div className="field">
            <span>Mode</span>
            <div className="segmented">
              {(["Regular", "Mock"] as SessionMode[]).map((m) => (
                <button
                  type="button"
                  key={m}
                  className={mode === m ? "seg-item is-active" : "seg-item"}
                  onClick={() => setMode(m)}
                >
                  {m}
                </button>
              ))}
            </div>
          </div>

          <label className="field">
            <span>Instructions (optional)</span>
            <textarea
              rows={4}
              value={instructions}
              onChange={(e) => setInstructions(e.target.value)}
              placeholder="Notes, rules or a brief the assistant should follow during the call."
            />
          </label>
        </div>

        <footer className="modal-foot">
          <button type="button" className="btn ghost" onClick={onClose}>
            Cancel
          </button>
          <button type="submit" className="btn primary" disabled={!canSave}>
            Create session
          </button>
        </footer>
      </form>
    </div>
  );
}
