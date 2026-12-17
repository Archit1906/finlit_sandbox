import type { ReactNode } from "react";
import { ApplicationShell } from "@/components/layout/application-shell";
import "./workspace.css";

export const metadata = {
  title: {
    default: "Workspace directory | FinLit Sandbox",
    template: "%s | FinLit Sandbox",
  },
};
export default function WorkspaceLayout({ children }: { children: ReactNode }) {
  return <ApplicationShell>{children}</ApplicationShell>;
}
