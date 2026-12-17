import { CircleCheck, CircleAlert, Info, TriangleAlert } from "lucide-react";
import type { ReactNode } from "react";

const icons = {
  positive: CircleCheck,
  negative: CircleAlert,
  warning: TriangleAlert,
  information: Info,
};
export function Status({
  tone,
  children,
}: {
  tone: keyof typeof icons;
  children: ReactNode;
}) {
  const Icon = icons[tone];
  return (
    <span className={`status tone-${tone}`}>
      <Icon size={16} aria-hidden="true" />
      {children}
    </span>
  );
}
export function EmptyState({
  title,
  description,
}: {
  title: string;
  description: string;
}) {
  return (
    <div className="state">
      <strong>{title}</strong>
      <p>{description}</p>
    </div>
  );
}
export function Skeleton({ label }: { label: string }) {
  return (
    <div className="state" role="status">
      <span>{label}</span>
      <span className="skeleton" aria-hidden="true" />
    </div>
  );
}
