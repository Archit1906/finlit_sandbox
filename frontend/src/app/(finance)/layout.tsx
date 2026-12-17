import { ApplicationShell } from "@/components/layout/application-shell";
import "../workspace/workspace.css";
import "./finance.css";
export default function Layout({ children }: { children: React.ReactNode }) {
  return <ApplicationShell>{children}</ApplicationShell>;
}
