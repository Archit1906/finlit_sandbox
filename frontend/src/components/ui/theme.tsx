"use client";
import { useEffect, useState } from "react";
import { themeKey as key } from "@/lib/theme-preference";
type Theme = "light" | "dark" | "system";

function apply(value: Theme) {
  if (value === "system") delete document.documentElement.dataset.theme;
  else document.documentElement.dataset.theme = value;
}

export function ThemeSelect() {
  const [theme, setTheme] = useState<Theme>("system");
  useEffect(() => {
    function sync() {
      let value: string | null = null;
      try {
        value = localStorage.getItem(key);
      } catch {}
      const preference =
        value === "light" || value === "dark" ? value : "system";
      apply(preference);
      setTheme(preference);
    }
    sync();
    window.addEventListener("storage", sync);
    window.addEventListener("finlit-theme-change", sync);
    return () => {
      window.removeEventListener("storage", sync);
      window.removeEventListener("finlit-theme-change", sync);
    };
  }, []);
  return (
    <label className="theme-select">
      Theme
      <select
        className="control"
        value={theme}
        onChange={(event) => {
          const value = event.target.value as Theme;
          apply(value);
          setTheme(value);
          try {
            if (value === "system") localStorage.removeItem(key);
            else localStorage.setItem(key, value);
            window.dispatchEvent(new Event("finlit-theme-change"));
          } catch {}
        }}
      >
        <option value="system">System</option>
        <option value="light">Light</option>
        <option value="dark">Dark</option>
      </select>
    </label>
  );
}
