"use client";
import { Dialog } from "radix-ui";
import { Search, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { searchDestinations } from "./navigation";

export function CommandPalette() {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [active, setActive] = useState(0);
  const router = useRouter();
  const list = useRef<HTMLDivElement>(null);
  const results = searchDestinations(query);
  function changeOpen(next: boolean) {
    setOpen(next);
    if (!next) {
      setQuery("");
      setActive(0);
    }
  }
  useEffect(() => {
    function shortcut(event: KeyboardEvent) {
      if (
        (event.ctrlKey || event.metaKey) &&
        event.key.toLowerCase() === "k" &&
        !event.altKey &&
        !event.isComposing
      ) {
        event.preventDefault();
        if (!document.querySelector('[role="dialog"]')) setOpen(true);
      }
    }
    window.addEventListener("keydown", shortcut);
    return () => window.removeEventListener("keydown", shortcut);
  }, []);
  useEffect(() => {
    list.current?.children[active]?.scrollIntoView({ block: "nearest" });
  }, [active]);
  function go(href: string) {
    changeOpen(false);
    router.push(href);
  }
  return (
    <Dialog.Root open={open} onOpenChange={changeOpen}>
      <Dialog.Trigger
        className="shell-search"
        aria-keyshortcuts="Control+k Meta+k"
      >
        <Search size={17} />
        <span>Search destinations</span> <kbd>Ctrl K</kbd>
      </Dialog.Trigger>
      <Dialog.Portal>
        <Dialog.Overlay className="dialog-overlay shell-shade" />
        <Dialog.Content className="shell-palette" aria-describedby={undefined}>
          <Dialog.Title className="sr-only">Search destinations</Dialog.Title>
          <div className="palette-input">
            <Search size={20} aria-hidden="true" />
            <input
              role="combobox"
              aria-expanded="true"
              aria-controls="shell-results"
              aria-autocomplete="list"
              aria-activedescendant={
                results.length ? `result-${active}` : undefined
              }
              aria-label="Search destinations"
              placeholder="Search destinations"
              value={query}
              onChange={(event) => {
                setQuery(event.target.value);
                setActive(0);
                if (list.current) list.current.scrollTop = 0;
              }}
              onKeyDown={(event) => {
                if (event.nativeEvent.isComposing || !results.length) return;
                if (event.key === "Enter") {
                  event.preventDefault();
                  go(results[active].href);
                }
                if (event.key === "ArrowDown" || event.key === "ArrowUp") {
                  event.preventDefault();
                  const delta = event.key === "ArrowDown" ? 1 : -1;
                  setActive(
                    (index) =>
                      (index + delta + results.length) % results.length,
                  );
                }
              }}
            />
            <Dialog.Close aria-label="Close search">
              <X size={18} />
            </Dialog.Close>
          </div>
          <div
            ref={list}
            role="listbox"
            id="shell-results"
            aria-label="Destinations"
          >
            {results.map((item, index) => (
              <div
                key={item.href}
                id={`result-${index}`}
                role="option"
                tabIndex={-1}
                aria-selected={index === active}
                onPointerMove={() => setActive(index)}
                onMouseDown={(e) => e.preventDefault()}
                onClick={() => go(item.href)}
                onKeyDown={(event) => {
                  if (event.key === "Enter") go(item.href);
                }}
              >
                {item.label}
                <small>{item.group}</small>
              </div>
            ))}
          </div>
          <div
            role="status"
            className={results.length ? "sr-only" : "search-empty"}
          >
            {results.length
              ? `${results.length} destinations`
              : "No matching destinations"}
          </div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
