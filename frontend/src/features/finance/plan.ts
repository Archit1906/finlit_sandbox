import { settings, type Directory } from "./profiles";
import { initial, loadProfiles, type Setup } from "@/features/public/profiles";

export type Allocation = {
  category: string;
  kind: "Expense" | "Transfer";
  amount: string;
};
export type Goal = {
  name: string;
  target: string;
  saved: string;
  deadline: string;
};
export type Plan = { allocations: Allocation[]; goals: Goal[] };
export type Summary = {
  net_worth: string;
  cash: string;
  investments: string;
  debt: string;
  expenses: string;
  transfers: string;
  surplus: string;
  unallocated: string;
  progress: (string | null)[];
  assets: Record<string, string>;
};
export const example: Setup = {
  ...initial,
  name: "Example household",
  persona: "Working professional",
  income: "80000",
  savings: "124850",
  expenses: "41200",
  debt: "30000",
  goals: ["Emergency fund", "Higher education"],
};
const examplePlan: Plan = {
  allocations: [
    { category: "Housing", kind: "Expense", amount: "22000" },
    { category: "Food", kind: "Expense", amount: "9000" },
    { category: "Transport", kind: "Expense", amount: "4000" },
    { category: "Insurance", kind: "Expense", amount: "1200" },
    { category: "Other expenses", kind: "Expense", amount: "5000" },
    { category: "Investments", kind: "Transfer", amount: "15000" },
  ],
  goals: [
    {
      name: "Emergency fund",
      target: "150000",
      saved: "90000",
      deadline: "2027-06",
    },
    {
      name: "Higher education",
      target: "200000",
      saved: "30000",
      deadline: "2028-08",
    },
  ],
};
export function blankGoal(name = ""): Goal {
  return { name, target: "0", saved: "0", deadline: "" };
}
export const planKey = (id: string) => `finlit.plan.v1.${id}`;
export function getContext(id: string, account: Directory | null) {
  const current = account?.profiles.find(
    (p) => p.state === "available" && id === `account:${p.id}`,
  );
  let profiles: ReturnType<typeof loadProfiles> = [];
  try {
    profiles = loadProfiles().filter(
      (p) => p.setup.mode === "Financial life" && !p.id.startsWith("account:"),
    );
  } catch {
    if (!account) throw Error("Browser storage unavailable.");
  }
  if (current) {
    const setup = settings(current.setup);
    const plan: Plan = current.plan ?? {
      allocations: [
        {
          category: "Essential expenses",
          kind: "Expense",
          amount: current.setup.essential,
        },
        {
          category: "Discretionary expenses",
          kind: "Expense",
          amount: current.setup.discretionary,
        },
      ],
      goals: setup.goals.map(blankGoal),
    };
    return { id, profiles, setup, plan, raw: null, current, account };
  }
  const setup =
    id === "example"
      ? example
      : profiles.find((profile) => profile.id === id)?.setup;
  if (!setup)
    throw new Error(
      "This life profile is unavailable. Select another profile.",
    );
  const raw = localStorage.getItem(planKey(id));
  const plan: Plan = raw
    ? JSON.parse(raw)
    : id === "example"
      ? examplePlan
      : {
          allocations: [
            {
              category: "Living expenses",
              amount: setup.expenses,
              kind: "Expense",
            },
          ],
          goals: setup.goals.map(blankGoal),
        };
  return { id, profiles, setup, plan, raw, current, account };
}
export type Context = ReturnType<typeof getContext>;
export async function summarize(
  context: Context,
  plan: Plan,
  signal?: AbortSignal,
): Promise<Summary> {
  const { income, savings, debt, mode } = context.setup;
  const response = await fetch("/api/planning/summary", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    signal,
    body: JSON.stringify({
      mode,
      income,
      savings,
      debt,
      example: context.id === "example",
      allocations: plan.allocations,
      goals: plan.goals,
    }),
  });
  if (response.status === 422)
    throw new Error(
      "Check category names, dates and amounts. Use positive rupee amounts or zero, with up to two decimal places.",
    );
  if (!response.ok)
    throw new Error(
      "The planning service is unavailable. Start FastAPI and retry.",
    );
  return response.json();
}
