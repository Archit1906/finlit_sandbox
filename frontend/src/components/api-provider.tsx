"use client";
import { QueryClientProvider } from "@tanstack/react-query";
import { useEffect, type ReactNode } from "react";
import { monitor, queries, useConnection } from "@/lib/api";
import { Button } from "./ui/button";

export function ApiProvider({ children }: { children: ReactNode }) {
  const { offline, checking, blocked } = useConnection();
  useEffect(monitor, []);
  return (
    <QueryClientProvider client={queries}>
      {blocked ? (
        <main>
          <p role="alert">
            Could not verify your session. Reconnect to view private records.
          </p>
          <Button onClick={() => location.reload()}>Reload</Button>
        </main>
      ) : (
        <>
          {checking && (
            <span className="sr-only" role="status">
              Checking identity…
            </span>
          )}
          {offline && (
            <p role="alert">
              Connection interrupted. Saved values may be stale.
            </p>
          )}
          {children}
        </>
      )}
    </QueryClientProvider>
  );
}
