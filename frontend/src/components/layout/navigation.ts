import {
  LayoutGrid,
  Wallet,
  ChartCandlestick,
  BrainCircuit,
  GraduationCap,
  FolderOpen,
} from "lucide-react";

export const livePaths = [
  "reports",
  "settings",
  "saved-simulations",
  "notifications",
  "intelligence/mentor",
  "learn",
  "learn/quizzes",
  "learn/fraud",
  "learn/missions",
  "learn/achievements",
  "learn/leaderboard",
  "intelligence/health",
  "intelligence/behavior",
  "intelligence/replay",
  "intelligence/lab",
  "markets/stocks",
  "markets/crypto",
  "markets/watchlists",
  "markets/orders",
  "markets/journal",
  "markets/replay",
  "simulation",
  "dashboard",
  "profile",
  "budget",
  "debt",
  "insurance",
  "goals",
  "events",
  "markets/portfolio",
];

export const groups = [
  {
    title: "Overview",
    icon: LayoutGrid,
    items: [
      ["Dashboard", "dashboard", "summary net worth"],
      ["Financial Profile", "profile", "persona income"],
    ],
  },
  {
    title: "Life Simulation",
    icon: Wallet,
    items: [
      ["Life Simulator", "simulation", "timeline monthly"],
      ["Budget Planner", "budget", "expenses spending"],
      ["Debt & Credit", "debt", "loans emi"],
      ["Insurance", "insurance", "policy coverage"],
      ["Financial Goals", "goals", "savings"],
      ["Financial Events", "events", "shocks"],
    ],
  },
  {
    title: "Markets",
    icon: ChartCandlestick,
    items: [
      ["Stock Market", "markets/stocks", "equities shares"],
      ["Crypto Market", "markets/crypto", "cryptocurrency bitcoin"],
      ["Investment Portfolio", "markets/portfolio", "holdings allocation"],
      ["Watchlists", "markets/watchlists", "assets"],
      ["Trading Journal", "markets/journal", "orders"],
      ["Market Replay", "markets/replay", "historical"],
    ],
  },
  {
    title: "Intelligence",
    icon: BrainCircuit,
    items: [
      ["Financial Health", "intelligence/health", "score"],
      ["Behavioral Analytics", "intelligence/behavior", "patterns"],
      ["Decision Replay", "intelligence/replay", "alternatives"],
      ["Future Laboratory", "intelligence/lab", "monte carlo risk"],
      ["AI Mentor", "intelligence/mentor", "feedback"],
    ],
  },
  {
    title: "Learning",
    icon: GraduationCap,
    items: [
      ["Learning Academy", "learn", "lessons quizzes"],
      ["Fraud Simulator", "learn/fraud", "scams phishing"],
      ["Missions & Challenges", "learn/missions", "practice"],
      ["Achievements", "learn/achievements", "badges"],
      ["Leaderboard", "learn/leaderboard", "rankings"],
    ],
  },
  {
    title: "Workspace",
    icon: FolderOpen,
    items: [
      ["Reports", "reports", "summary"],
      ["Saved Simulations", "saved-simulations", "sessions"],
      ["Notifications", "notifications", "decisions inbox"],
      ["Settings", "settings", "preferences"],
    ],
  },
].map(({ title, icon, items }) => ({
  title,
  icon,
  items: items.map(([label, path, keywords]) => ({
    label,
    href: livePaths.includes(path) ? `/${path}` : `/workspace/${path}`,
    preview: `/workspace/${path}`,
    group: title,
    keywords,
  })),
}));

export const destinations = groups.flatMap((group) => group.items);
export function searchDestinations(query: string) {
  const words = query.trim().toLowerCase().split(/\s+/);
  return destinations.filter((item) => {
    const text = [item.label, item.group, item.keywords]
      .join(" ")
      .toLowerCase();
    return words.every((word) => text.includes(word));
  });
}
