import { useState } from "react";
import { providers, type Settings } from "./settings";
import { CloseIcon } from "./Icons";

type Props = {
  settings: Settings;
  onClose: () => void;
  onSave: (settings: Settings) => void;
};

const languages = [
  { code: "en-US", label: "English" },
  { code: "en-GB", label: "English (UK)" },
  { code: "es-ES", label: "Spanish" },
  { code: "de-DE", label: "German" },
  { code: "fr-FR", label: "French" },
  { code: "pt-BR", label: "Portuguese" },
  { code: "hi-IN", label: "Hindi" },
  { code: "ja-JP", label: "Japanese" },
];

export default function SettingsModal({ settings, onClose, onSave }: Props) {
  const [draft, setDraft] = useState<Settings>(settings);

  function set<K extends keyof Settings>(key: K, value: Settings[K]) {
    setDraft((prev) => ({ ...prev, [key]: value }));
  }

  return (
    <div className="modal-layer">
      <button className="drawer-scrim" aria-label="Close" onClick={onClose} />
      <form
        className="modal wide"
        aria-label="Settings"
        onSubmit={(e) => {
          e.preventDefault();
          onSave(draft);
        }}
      >
        <header className="modal-head">
          <div>
            <h2>Settings</h2>
            <p>Add one key. There is no time limit and no credits in this app.</p>
          </div>
          <button type="button" className="icon-btn" onClick={onClose} aria-label="Close">
            <CloseIcon size={18} />
          </button>
        </header>

        <div className="modal-body">
          <div className="preset-row">
            {providers.map((p) => (
              <button
                type="button"
                key={p.name}
                className={
                  draft.baseUrl === p.baseUrl ? "preset is-active" : "preset"
                }
                onClick={() =>
                  setDraft((prev) => ({
                    ...prev,
                    baseUrl: p.baseUrl,
                    model: p.model,
                    apiKey: p.name === "Ollama (local)" ? "" : prev.apiKey,
                  }))
                }
                title={p.note}
              >
                {p.name}
              </button>
            ))}
          </div>

          <label className="field">
            <span>API key</span>
            <input
              type="password"
              value={draft.apiKey}
              onChange={(e) => set("apiKey", e.target.value)}
              placeholder="Paste your key (stored only in this browser)"
              autoComplete="off"
            />
            <small className="hint">
              The key stays in this browser. Ollama on your computer needs no key.
            </small>
          </label>

          <div className="field-row">
            <label className="field">
              <span>Base URL</span>
              <input value={draft.baseUrl} onChange={(e) => set("baseUrl", e.target.value)} />
            </label>
            <label className="field">
              <span>Model</span>
              <input value={draft.model} onChange={(e) => set("model", e.target.value)} />
            </label>
          </div>

          <label className="field">
            <span>How the assistant answers</span>
            <textarea
              rows={4}
              value={draft.instructions}
              onChange={(e) => set("instructions", e.target.value)}
            />
          </label>

          <label className="field">
            <span>Speech language</span>
            <select
              value={draft.language}
              onChange={(e) => set("language", e.target.value)}
            >
              {languages.map((l) => (
                <option key={l.code} value={l.code}>
                  {l.label}
                </option>
              ))}
            </select>
          </label>
        </div>

        <footer className="modal-foot">
          <button type="button" className="btn ghost" onClick={onClose}>
            Cancel
          </button>
          <button type="submit" className="btn primary">
            Save settings
          </button>
        </footer>
      </form>
    </div>
  );
}
