import type { ComponentProps } from "react";
import { cn } from "@/lib/utils";

export function Button({
  variant = "primary",
  className,
  type = "button",
  ...props
}: ComponentProps<"button"> & { variant?: "primary" | "secondary" }) {
  return (
    <button
      type={type}
      className={cn(
        "action",
        variant === "secondary" && "action-secondary",
        className,
      )}
      {...props}
    />
  );
}
