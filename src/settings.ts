export type Settings = {
  apiKey: string;
  baseUrl: string;
  model: string;
  instructions: string;
  language: string;
};

export const defaultSettings: Settings = {
  apiKey: "",
  baseUrl: "https://api.openai.com/v1",
  model: "gpt-4o-mini",
  instructions:
    "You are my live call assistant. Write the exact words I should say next. Use first person, short sentences and plain English. No lists unless the question needs one. Do not invent facts that are not in the context.",
  language: "en-US",
};

const SETTINGS_KEY = "parakeet.settings";
const SESSIONS_KEY = "parakeet.sessions";

export function loadSettings(): Settings {
  try {
    const raw = localStorage.getItem(SETTINGS_KEY);
    if (!raw) return defaultSettings;
    return { ...defaultSettings, ...(JSON.parse(raw) as Partial<Settings>) };
  } catch {
    return defaultSettings;
  }
}

export function saveSettings(settings: Settings) {
  try {
    localStorage.setItem(SETTINGS_KEY, JSON.stringify(settings));
  } catch {
    /* storage can be full or blocked; the app still works this session */
  }
}

export function loadSessions<T>(): T | null {
  try {
    const raw = localStorage.getItem(SESSIONS_KEY);
    return raw ? (JSON.parse(raw) as T) : null;
  } catch {
    return null;
  }
}

export function saveSessions<T>(sessions: T) {
  try {
    localStorage.setItem(SESSIONS_KEY, JSON.stringify(sessions));
  } catch {
    /* ignore */
  }
}

export type Provider = { name: string; baseUrl: string; model: string; note: string };

export const providers: Provider[] = [
  {
    name: "OpenAI",
    baseUrl: "https://api.openai.com/v1",
    model: "gpt-4o-mini",
    note: "Key from platform.openai.com",
  },
  {
    name: "Groq",
    baseUrl: "https://api.groq.com/openai/v1",
    model: "llama-3.3-70b-versatile",
    note: "Free tier, fast answers",
  },
  {
    name: "OpenRouter",
    baseUrl: "https://openrouter.ai/api/v1",
    model: "meta-llama/llama-3.3-70b-instruct:free",
    note: "Has free models",
  },
  {
    name: "Ollama (local)",
    baseUrl: "http://localhost:11434/v1",
    model: "llama3.2",
    note: "No key, runs on your computer",
  },
];
