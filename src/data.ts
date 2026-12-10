export type SessionState = "Live" | "Ready to Start" | "Ended";
export type SessionMode = "Regular" | "Mock";

export type Line = { speaker: string; time: string; text: string };

export type Session = {
  id: string;
  title: string;
  subtitle: string;
  mode: SessionMode;
  duration: string;
  created: string;
  saveTranscript: boolean;
  state: SessionState;
  durationSeconds?: number;
  transcript?: Line[];
};

export const initialSessions: Session[] = [
  {
    id: "discovery",
    title: "Discovery Call",
    subtitle: "New inbound lead",
    mode: "Regular",
    duration: "—",
    created: "Today",
    saveTranscript: true,
    state: "Ready to Start",
  },
  {
    id: "renewal",
    title: "Renewal Review",
    subtitle: "Contract ends in June",
    mode: "Regular",
    duration: "—",
    created: "3 Jun",
    saveTranscript: true,
    state: "Ready to Start",
  },
  {
    id: "vendor",
    title: "Vendor Onboarding",
    subtitle: "Access checklist",
    mode: "Regular",
    duration: "—",
    created: "3 Jun",
    saveTranscript: true,
    state: "Ready to Start",
  },
  {
    id: "product-demo",
    title: "Product Demo",
    subtitle: "Second call, ops team",
    mode: "Regular",
    duration: "28m 12s",
    created: "28 May",
    saveTranscript: true,
    state: "Ended",
  },
  {
    id: "quarterly",
    title: "Quarterly Review",
    subtitle: "Numbers and next quarter",
    mode: "Regular",
    duration: "37m 41s",
    created: "15 May",
    saveTranscript: true,
    state: "Ended",
  },
  {
    id: "partnership",
    title: "Partnership Intro",
    subtitle: "Intro from a mutual client",
    mode: "Regular",
    duration: "46m 5s",
    created: "28 Apr",
    saveTranscript: true,
    state: "Ended",
  },
  {
    id: "support",
    title: "Support Escalation",
    subtitle: "Follow-up on last week",
    mode: "Regular",
    duration: "59m 38s",
    created: "17 Apr",
    saveTranscript: true,
    state: "Ended",
  },
  {
    id: "contract",
    title: "Contract Review",
    subtitle: "Redlines to walk through",
    mode: "Regular",
    duration: "32m 9s",
    created: "9 Apr",
    saveTranscript: true,
    state: "Ended",
  },
  {
    id: "technical",
    title: "Technical Deep Dive",
    subtitle: "Integration questions",
    mode: "Regular",
    duration: "41m 27s",
    created: "30 Mar",
    saveTranscript: true,
    state: "Ended",
  },
  {
    id: "design",
    title: "Design Review",
    subtitle: "Feedback on the new flow",
    mode: "Regular",
    duration: "24m 46s",
    created: "22 Mar",
    saveTranscript: true,
    state: "Ended",
  },
  {
    id: "weekly",
    title: "Weekly Sync",
    subtitle: "Standing account call",
    mode: "Regular",
    duration: "52m 14s",
    created: "14 Mar",
    saveTranscript: true,
    state: "Ended",
  },
];

export function sampleTranscript(session: Session): Line[] {
  return [
    {
      speaker: "Them",
      time: "00:41",
      text: `Thanks for making time. We wanted to walk through ${session.subtitle.toLowerCase()} before the week ends.`,
    },
    {
      speaker: "You",
      time: "01:12",
      text: "Happy to. I have the notes from our last call, so we can go straight to the open points.",
    },
    {
      speaker: "Them",
      time: "03:48",
      text: "The main question is how fast we can move, and what the team needs from us to start.",
    },
    {
      speaker: "You",
      time: "04:20",
      text: "Two steps: confirm the owners today, then we send a short plan with dates. I can have that with you tomorrow.",
    },
  ];
}

export function secondsToText(total: number): string {
  const h = Math.floor(total / 3600);
  const m = Math.floor((total % 3600) / 60);
  const s = total % 60;
  if (h > 0) return `${h}h ${m}m ${s}s`;
  if (m > 0) return `${m}m ${s}s`;
  return `${s}s`;
}

export function clockText(total: number): string {
  const h = Math.floor(total / 3600);
  const m = Math.floor((total % 3600) / 60);
  const s = total % 60;
  const pad = (n: number) => String(n).padStart(2, "0");
  return h > 0 ? `${h}:${pad(m)}:${pad(s)}` : `${pad(m)}:${pad(s)}`;
}
