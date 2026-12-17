export const personas = [
  {
    name: "College student",
    income: "8000",
    savings: "20000",
    difficulty: "Beginner",
  },
  {
    name: "Fresh graduate",
    income: "35000",
    savings: "100000",
    difficulty: "Beginner",
  },
  {
    name: "Working professional",
    income: "80000",
    savings: "300000",
    difficulty: "Intermediate",
  },
  { name: "Freelancer", income: "", savings: "75000", difficulty: "Advanced" },
  {
    name: "Family breadwinner",
    income: "60000",
    savings: "150000",
    difficulty: "Advanced",
  },
  { name: "Entrepreneur", income: "", savings: "500000", difficulty: "Expert" },
  { name: "Custom profile", income: "", savings: "", difficulty: "Beginner" },
];
export const goals = [
  "Emergency fund",
  "Vehicle",
  "Home",
  "Debt repayment",
  "Higher education",
  "Retirement",
];
export const difficulties = ["Beginner", "Intermediate", "Advanced", "Expert"];
export const modes = ["Financial life", "Stock practice", "Crypto practice"];
export const amounts = {
  income: "Monthly income",
  savings: "Starting savings",
  expenses: "Monthly expenses",
  debt: "Outstanding debt",
};
export const amountKeys = Object.keys(amounts) as (keyof typeof amounts)[];
export const moneyPattern = "[0-9]{1,12}([.][0-9]{1,2})?";
export const initial = {
  name: "",
  mode: modes[0],
  persona: "",
  income: "",
  savings: "",
  expenses: "",
  debt: "",
  age: "",
  dependents: "",
  risk: "Moderate",
  difficulty: difficulties[0],
  goals: [] as string[],
};
export type Setup = typeof initial;
export const riskLevels = ["Low", "Moderate", "High"];
export function validSetup(data: Setup) {
  if (
    !data ||
    typeof data.name !== "string" ||
    !data.name.trim() ||
    data.name.length > 40 ||
    !modes.includes(data.mode)
  )
    return false;
  if (data.mode !== modes[0]) return true;
  return (
    personas.some((p) => p.name === data.persona) &&
    amountKeys.every(
      (key) =>
        typeof data[key] === "string" &&
        new RegExp(`^${moneyPattern}$`).test(data[key]),
    ) &&
    difficulties.includes(data.difficulty) &&
    riskLevels.includes(data.risk) &&
    Array.isArray(data.goals) &&
    data.goals.length > 0 &&
    data.goals.every((goal) => goals.includes(goal)) &&
    (data.persona !== "Custom profile" ||
      (typeof data.age === "string" &&
        /^[1-9][0-9]{0,2}$/.test(data.age) &&
        typeof data.dependents === "string" &&
        /^[0-9]{1,2}$/.test(data.dependents)))
  );
}
const prefix = "finlit.practice.v1.";
export type SavedProfile = { id: string; setup: Setup };
export function loadProfiles() {
  const profiles: SavedProfile[] = [];
  for (const key of Object.keys(localStorage)) {
    if (!key.startsWith(prefix)) continue;
    const raw = localStorage.getItem(key);
    if (!raw) continue;
    try {
      const setup = { ...initial, ...JSON.parse(raw) };
      if (validSetup(setup))
        profiles.push({ id: key.slice(prefix.length), setup });
    } catch {
      /* Ignore unreadable entries without changing other profiles. */
    }
  }
  return profiles;
}
export function saveProfile(setup: Setup) {
  if (!validSetup(setup)) throw new Error("Invalid setup");
  const id = crypto.randomUUID();
  const record =
    setup.mode !== modes[0]
      ? { name: setup.name, mode: setup.mode }
      : setup.persona === "Custom profile"
        ? setup
        : { ...setup, age: "", dependents: "" };
  localStorage.setItem(prefix + id, JSON.stringify(record));
  return id;
}
export function deleteProfile(id: string) {
  localStorage.removeItem(prefix + id);
  localStorage.removeItem(`finlit.plan.v1.${id}`);
  if (sessionStorage.getItem("finlit.activeLife") === id)
    sessionStorage.removeItem("finlit.activeLife");
}
export function destination(mode: string, id?: string) {
  if (mode === "Stock practice") return "/workspace/markets/stocks";
  if (mode === "Crypto practice") return "/workspace/markets/crypto";
  return id ? `/dashboard?profile=${encodeURIComponent(id)}` : "/dashboard";
}
