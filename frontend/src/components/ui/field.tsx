import { useId, type ComponentProps } from "react";
import { cn } from "@/lib/utils";

type FieldProps = ComponentProps<"input"> & {
  label: string;
  hint?: string;
  error?: string;
};
export function Field({
  label,
  hint,
  error,
  id,
  className,
  "aria-describedby": describedBy,
  ...input
}: FieldProps) {
  const generated = useId();
  const field = id ?? generated;
  const description = [
    describedBy,
    hint && `${field}-hint`,
    error && `${field}-error`,
  ]
    .filter(Boolean)
    .join(" ");
  return (
    <div className="field">
      <label htmlFor={field}>{label}</label>
      <input
        {...input}
        className={cn("control", className)}
        id={field}
        aria-invalid={error ? true : input["aria-invalid"]}
        aria-describedby={description || undefined}
      />
      {hint && <small id={`${field}-hint`}>{hint}</small>}
      {error && (
        <small className="tone-negative" id={`${field}-error`}>
          {error}
        </small>
      )}
    </div>
  );
}
