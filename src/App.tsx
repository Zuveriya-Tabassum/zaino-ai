import { useEffect, useMemo, useState } from "react";
import { initialSessions, secondsToText, type Session } from "./data";
import CreateSessionModal from "./CreateSessionModal";
import TranscriptDrawer from "./TranscriptDrawer";
import LiveSession from "./LiveSession";
import SettingsModal from "./SettingsModal";
import { loadSessions, loadSettings, saveSessions, saveSettings, type Settings } from "./settings";
import {
  DocIcon,
  FolderIcon,
  ImageIcon,
  MicIcon,
  MoonIcon,
  PanelIcon,
  ParakeetLogo,
  PlusIcon,
  SearchIcon,
  SparkIcon,
  SunIcon,
  WavesIcon,
} from "./Icons";

type Tab = "All" | "Regular" | "Mock";
type Theme = "light" | "dark";
type View = { name: "dashboard" } | { name: "live"; id: string };

export default function App() {
  const [sessions, setSessions] = useState<Session[]>(
    () => loadSessions<Session[]>() ?? initialSessions,
  );
  const [settings, setSettings] = useState<Settings>(loadSettings);
  const [tab, setTab] = useState<Tab>("All");
  const [query, setQuery] = useState("");
  const [theme, setTheme] = useState<Theme>("light");
  const [creating, setCreating] = useState(false);
  const [editingSettings, setEditingSettings] = useState(false);
  const [openId, setOpenId] = useState<string | null>(null);
  const [view, setView] = useState<View>({ name: "dashboard" });

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
  }, [theme]);

  useEffect(() => {
    saveSessions(sessions);
  }, [sessions]);

  useEffect(() => {
    saveSettings(settings);
  }, [settings]);

  const counts = useMemo(
    () => ({
      All: sessions.length,
      Regular: sessions.filter((s) => s.mode === "Regular").length,
      Mock: sessions.filter((s) => s.mode === "Mock").length,
    }),
    [sessions],
  );

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return sessions.filter((s) => {
      const tabOk = tab === "All" || s.mode === tab;
      const queryOk =
        q.length === 0 ||
        s.title.toLowerCase().includes(q) ||
        s.subtitle.toLowerCase().includes(q);
      return tabOk && queryOk;
    });
  }, [sessions, tab, query]);

  const active = filtered.filter((s) => s.state !== "Ended");
  const past = filtered.filter((s) => s.state === "Ended");
  const openSession = sessions.find((s) => s.id === openId) ?? null;
  const liveSession = view.name === "live" ? sessions.find((s) => s.id === view.id) : undefined;

  function updateSession(id: string, patch: Partial<Session>) {
    setSessions((prev) => prev.map((s) => (s.id === id ? { ...s, ...patch } : s)));
  }

  function startSession(id: string) {
    updateSession(id, { state: "Live" });
    setView({ name: "live", id });
  }

  function quickCall() {
    const id = `session-${Date.now()}`;
    const next: Session = {
      id,
      title: "Quick call",
      subtitle: "Started without a plan",
      mode: "Regular",
      duration: "—",
      created: "Today",
      saveTranscript: true,
      state: "Live",
      transcript: [],
    };
    setSessions((prev) => [next, ...prev]);
    setView({ name: "live", id });
  }

  function leaveLive(id: string, seconds: number, lines: NonNullable<Session["transcript"]>) {
    updateSession(id, {
      transcript: lines,
      durationSeconds: seconds,
      duration: seconds > 0 ? secondsToText(seconds) : "—",
    });
    setView({ name: "dashboard" });
  }

  function endLive(id: string, seconds: number, lines: NonNullable<Session["transcript"]>) {
    updateSession(id, {
      state: "Ended",
      transcript: lines,
      durationSeconds: seconds,
      duration: secondsToText(seconds),
      saveTranscript: true,
    });
    setView({ name: "dashboard" });
  }

  function toggleTranscript(id: string) {
    setSessions((prev) =>
      prev.map((s) => (s.id === id ? { ...s, saveTranscript: !s.saveTranscript } : s)),
    );
  }

  function createSession(data: { title: string; subtitle: string; mode: Session["mode"] }) {
    const next: Session = {
      id: `session-${Date.now()}`,
      title: data.title,
      subtitle: data.subtitle,
      mode: data.mode,
      duration: "—",
      created: "Today",
      saveTranscript: true,
      state: "Ready to Start",
      transcript: [],
    };
    setSessions((prev) => [next, ...prev]);
    setCreating(false);
    setTab(data.mode);
    setQuery("");
  }

  if (liveSession) {
    return (
      <div className="app">
        <LiveSession
          key={liveSession.id}
          session={liveSession}
          settings={settings}
          onBack={(seconds, lines) => leaveLive(liveSession.id, seconds, lines)}
          onEnd={(seconds, lines) => endLive(liveSession.id, seconds, lines)}
          onOpenSettings={() => setEditingSettings(true)}
        />
        {editingSettings && (
          <SettingsModal
            settings={settings}
            onClose={() => setEditingSettings(false)}
            onSave={(next) => {
              setSettings(next);
              setEditingSettings(false);
            }}
          />
        )}
      </div>
    );
  }

  return (
    <div className="app">
      <Sidebar
        theme={theme}
        onToggleTheme={() => setTheme(theme === "light" ? "dark" : "light")}
        onCreate={() => setCreating(true)}
        onLive={() => {
          const running = sessions.find((s) => s.state === "Live");
          if (running) startSession(running.id);
          else quickCall();
        }}
        onSettings={() => setEditingSettings(true)}
      />

      <main className="main">
        <div className="mobile-bar">
          <ParakeetLogo />
          <div className="mobile-actions">
            <button className="btn primary sm" onClick={() => {
              const running = sessions.find((s) => s.state === "Live");
              if (running) startSession(running.id);
              else quickCall();
            }}>
              <MicIcon size={14} /> Call Live
            </button>
            <button className="icon-btn" onClick={() => setEditingSettings(true)} aria-label="Settings">
              <SparkIcon size={16} />
            </button>
          </div>
        </div>
        <div className="page-head">
          <div>
            <h1>Call Sessions</h1>
            <p className="muted">Prepare for calls and review past sessions.</p>
          </div>
          <div className="head-actions">
            <span className="pill soft">Unlimited · no credits</span>
            <button className="btn primary" onClick={() => setCreating(true)}>
              <PlusIcon size={16} /> Create session
            </button>
          </div>
        </div>

        <div className="toolbar">
          <div className="segmented tabs" role="tablist">
            {(["All", "Regular", "Mock"] as Tab[]).map((t) => (
              <button
                key={t}
                role="tab"
                aria-selected={tab === t}
                className={tab === t ? "seg-item is-active" : "seg-item"}
                onClick={() => setTab(t)}
              >
                {t}
                <span className="count">{counts[t]}</span>
              </button>
            ))}
          </div>

          <div className="search-wrap">
            <SearchIcon size={15} className="search-icon" />
            <input
              className="search"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search sessions"
              aria-label="Search sessions"
            />
          </div>
        </div>

        <div className="table-card">
          <div className="row row-head">
            <span>Session</span>
            <span>Mode</span>
            <span>Duration</span>
            <span>Created</span>
            <span>Save transcript</span>
            <span>State</span>
            <span />
          </div>

          {active.length === 0 && past.length === 0 && (
            <div className="empty">
              <p>No sessions found.</p>
              <button
                className="btn ghost"
                onClick={() => {
                  setTab("All");
                  setQuery("");
                }}
              >
                Clear filters
              </button>
            </div>
          )}

          {active.length > 0 && (
            <section>
              <div className="group-head">
                Active sessions <span className="count">{active.length}</span>
              </div>
              {active.map((s) => (
                <SessionRow
                  key={s.id}
                  session={s}
                  onStart={startSession}
                  onOpen={setOpenId}
                  onToggleTranscript={toggleTranscript}
                />
              ))}
            </section>
          )}

          {past.length > 0 && (
            <section>
              <div className="group-head">
                Past sessions <span className="count">{past.length}</span>
              </div>
              {past.map((s) => (
                <SessionRow
                  key={s.id}
                  session={s}
                  onStart={startSession}
                  onOpen={setOpenId}
                  onToggleTranscript={toggleTranscript}
                />
              ))}
            </section>
          )}
        </div>
      </main>

      {creating && (
        <CreateSessionModal onClose={() => setCreating(false)} onCreate={createSession} />
      )}

      {openSession && (
        <TranscriptDrawer
          session={openSession}
          onClose={() => setOpenId(null)}
          onStart={() => {
            setOpenId(null);
            startSession(openSession.id);
          }}
        />
      )}

      {editingSettings && (
        <SettingsModal
          settings={settings}
          onClose={() => setEditingSettings(false)}
          onSave={(next) => {
            setSettings(next);
            setEditingSettings(false);
          }}
        />
      )}
    </div>
  );
}

function SessionRow({
  session,
  onStart,
  onOpen,
  onToggleTranscript,
}: {
  session: Session;
  onStart: (id: string) => void;
  onOpen: (id: string) => void;
  onToggleTranscript: (id: string) => void;
}) {
  const initials = session.title.slice(0, 1).toUpperCase();

  return (
    <div className="row">
      <div className="cell-session">
        <span className="avatar">{initials}</span>
        <span className="titles">
          <span className="title">{session.title}</span>
          <span className="subtitle">{session.subtitle}</span>
        </span>
      </div>
      <span className="cell muted">{session.mode}</span>
      <span className="cell mono">{session.duration}</span>
      <span className="cell">{session.created}</span>
      <span className="cell">
        <label className="switch">
          <input
            type="checkbox"
            checked={session.saveTranscript}
            onChange={() => onToggleTranscript(session.id)}
            aria-label={`Save transcript for ${session.title}`}
          />
          <span className="switch-track" />
        </label>
      </span>
      <span className="cell">
        {session.state === "Live" && (
          <span className="state live">
            <span className="dot" /> Live
          </span>
        )}
        {session.state === "Ready to Start" && (
          <span className="state ready">Ready to Start</span>
        )}
        {session.state === "Ended" && <span className="state">Ended</span>}
      </span>
      <span className="cell cell-action">
        {session.state === "Live" && (
          <button className="btn dark sm" onClick={() => onStart(session.id)}>
            Join session
          </button>
        )}
        {session.state === "Ready to Start" && (
          <button className="btn ghost sm" onClick={() => onStart(session.id)}>
            Start session
          </button>
        )}
        {session.state === "Ended" && (
          <button className="btn quiet sm" onClick={() => onOpen(session.id)}>
            View transcript
          </button>
        )}
      </span>
    </div>
  );
}

function Sidebar({
  theme,
  onToggleTheme,
  onCreate,
  onLive,
  onSettings,
}: {
  theme: Theme;
  onToggleTheme: () => void;
  onCreate: () => void;
  onLive: () => void;
  onSettings: () => void;
}) {
  return (
    <aside className="sidebar">
      <div className="brand">
        <ParakeetLogo />
        <span className="brand-ghost">
          <PanelIcon size={16} />
        </span>
      </div>

      <nav className="nav">
        <span className="nav-label">Call Assistant</span>

        <button className="nav-item" onClick={onCreate}>
          <span className="nav-badge">
            <PlusIcon size={14} />
          </span>
          Create session
        </button>

        <button className="nav-item is-active">
          <WavesIcon size={16} />
          Call Sessions
        </button>

        <button className="nav-item" onClick={onLive}>
          <MicIcon size={16} />
          Call Live
        </button>

        <span className="nav-label">Prepare</span>

        <button className="nav-item">
          <SparkIcon size={16} />
          Mock Interview
        </button>
        <button className="nav-item">
          <DocIcon size={16} />
          Resume Maker
        </button>
        <button className="nav-item">
          <ImageIcon size={16} />
          Headshots
        </button>
        <button className="nav-item">
          <FolderIcon size={16} />
          Documents
        </button>
      </nav>

      <div className="sidebar-foot">
        <div className="plan-card">
          <div className="plan-top">
            <span className="plan-name">Unlimited</span>
            <span className="plan-note">No credits</span>
          </div>
          <p className="plan-sub">Sessions run until you end them.</p>
        </div>

        <button className="nav-item" onClick={onSettings}>
          <SparkIcon size={16} />
          Settings
        </button>

        <button className="nav-item" onClick={onToggleTheme}>
          {theme === "light" ? <SunIcon size={16} /> : <MoonIcon size={16} />}
          Theme
          <span className="nav-value">{theme === "light" ? "Light" : "Dark"}</span>
        </button>

        <div className="user">
          <span className="avatar lg">AC</span>
          <span className="titles">
            <span className="title">Alex Cooper</span>
            <span className="subtitle">alex.cooper@gmail.com</span>
          </span>
        </div>
      </div>
    </aside>
  );
}
