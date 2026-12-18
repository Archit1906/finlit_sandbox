"use client";
import { useEffect, useState, type ReactNode } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Dialog, Popover } from "radix-ui";
import {
  Bell,
  ChartNoAxesCombined,
  ChevronDown,
  ChevronRight,
  Compass,
  Menu,
  PanelLeft,
  SunMoon,
  UserRound,
  X,
} from "lucide-react";
import { ThemeSelect } from "@/components/ui/theme";
import { CommandPalette } from "./command-palette";
import { destinations, groups } from "./navigation";

function Sidebar({
  compact = false,
  close,
  expand,
}: {
  compact?: boolean;
  close?: () => void;
  expand?: (title: string) => void;
}) {
  const pathname = usePathname();
  const current = destinations.find(
    (item) =>
      item.href === pathname ||
      (item.href === "/learn" &&
        pathname.startsWith("/learn/") &&
        !destinations.some((d) => d.href === pathname)) ||
      (item.href === "/intelligence/lab" &&
        pathname.startsWith("/intelligence/lab/")) ||
      (item.href.startsWith("/markets/") &&
        pathname.startsWith(`${item.href}/`)) ||
      (item.href === "/simulation" && pathname.startsWith("/simulation/")),
  );
  const [expanded, setExpanded] = useState(current?.group ?? "Overview");
  useEffect(() => {
    if (current) setExpanded(current.group);
  }, [current]);
  return (
    <nav aria-label="Workspace navigation" className="shell-nav">
      <Link
        href="/workspace"
        onClick={close}
        className="shell-brand"
        aria-label="FinLit Sandbox directory"
      >
        <ChartNoAxesCombined size={26} aria-hidden="true" />
        <span>FinLit Sandbox</span>
      </Link>
      <div className="nav-sections">
        <Link
          className="nav-entry"
          aria-label="Directory"
          title="Directory"
          aria-current={pathname === "/workspace" ? "page" : undefined}
          onClick={close}
          href="/workspace"
        >
          <Compass size={19} />
          <span>Directory</span>
        </Link>
        {groups.map(({ title, icon: Icon, items }) => {
          const open = !compact && expanded === title;
          return (
            <div
              key={title}
              className="nav-group"
              data-active={title === current?.group}
            >
              <button
                type="button"
                className="nav-entry"
                title={title}
                aria-label={title}
                aria-expanded={open}
                onClick={() => {
                  if (compact) expand?.(title);
                  setExpanded(open ? "" : title);
                }}
              >
                <Icon size={19} />
                <span>{title}</span>
                <ChevronDown size={15} className="nav-arrow" />
              </button>
              {open && (
                <ul>
                  {items.map((item) => (
                    <li key={item.href}>
                      <Link
                        onClick={close}
                        aria-current={current === item ? "page" : undefined}
                        href={item.href}
                      >
                        {item.label}
                      </Link>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          );
        })}
      </div>
    </nav>
  );
}

function ToolbarPanel({
  label,
  icon,
  children,
}: {
  label: string;
  icon: ReactNode;
  children: ReactNode;
}) {
  return (
    <Popover.Root>
      <Popover.Trigger aria-label={label} title={label} className="shell-tool">
        {icon}
      </Popover.Trigger>
      <Popover.Portal>
        <Popover.Content
          className="shell-popover"
          aria-label={label}
          align="end"
          sideOffset={10}
          collisionPadding={12}
        >
          {children}
        </Popover.Content>
      </Popover.Portal>
    </Popover.Root>
  );
}

export function ApplicationShell({ children }: { children: ReactNode }) {
  const path = usePathname();
  const current = destinations.find(
    (item) =>
      item.href === path ||
      (item.href === "/learn" &&
        path.startsWith("/learn/") &&
        !destinations.some((d) => d.href === path)) ||
      (item.href === "/intelligence/lab" &&
        path.startsWith("/intelligence/lab/")) ||
      (item.href.startsWith("/markets/") && path.startsWith(`${item.href}/`)) ||
      (item.href === "/simulation" && path.startsWith("/simulation/")),
  );
  const [compact, setCompact] = useState(false);
  const trading = path.startsWith("/markets") && path !== "/markets/portfolio";
  const [mobile, setMobile] = useState(false);
  useEffect(() => {
    const narrow = window.matchMedia("(max-width:1279px)");
    const drawer = window.matchMedia("(max-width:1023px)");
    function resize() {
      setCompact(trading || narrow.matches);
      setMobile(false);
    }
    resize();
    narrow.addEventListener("change", resize);
    drawer.addEventListener("change", resize);
    return () => {
      narrow.removeEventListener("change", resize);
      drawer.removeEventListener("change", resize);
    };
  }, [trading]);
  return (
    <div className="app-shell" data-compact={compact}>
      <a className="shell-skip" href="#workspace-content">
        Skip to content
      </a>
      <aside className="desktop-sidebar">
        <Sidebar compact={compact} expand={() => setCompact(false)} />
      </aside>
      <div className="shell-body">
        <header className="shell-topbar">
          <button
            type="button"
            aria-label={compact ? "Expand sidebar" : "Collapse sidebar"}
            className="shell-tool desktop-toggle"
            aria-expanded={!compact}
            onClick={() => setCompact(!compact)}
          >
            <PanelLeft size={19} />
          </button>
          <Dialog.Root open={mobile} onOpenChange={setMobile}>
            <Dialog.Trigger
              aria-label="Open navigation"
              className="shell-tool drawer-toggle"
            >
              <Menu size={21} />
            </Dialog.Trigger>
            <Dialog.Portal>
              <Dialog.Overlay className="dialog-overlay shell-shade" />
              <Dialog.Content
                className="shell-drawer"
                aria-describedby={undefined}
              >
                <Dialog.Title className="sr-only">Navigation</Dialog.Title>
                <Dialog.Close
                  className="drawer-close"
                  aria-label="Close navigation"
                >
                  <X size={19} />
                </Dialog.Close>
                <Sidebar close={() => setMobile(false)} />
              </Dialog.Content>
            </Dialog.Portal>
          </Dialog.Root>
          <nav aria-label="Breadcrumb" className="shell-crumbs">
            {current ? (
              <>
                <Link href="/workspace">Directory</Link>
                <ChevronRight size={14} />
                <span>{current.group}</span>
                <ChevronRight size={14} />
              </>
            ) : null}
            <span aria-current="page">{current?.label ?? "Directory"}</span>
          </nav>
          <div className="shell-tools">
            <CommandPalette />
            <ToolbarPanel label="Appearance" icon={<SunMoon size={19} />}>
              <ThemeSelect />
            </ToolbarPanel>
            <ToolbarPanel label="Notifications" icon={<Bell size={19} />}>
              <strong>Notifications</strong>
              <Popover.Close asChild>
                <Link href="/notifications">Review decisions and reports</Link>
              </Popover.Close>
            </ToolbarPanel>
            <ToolbarPanel label="Account" icon={<UserRound size={19} />}>
              <Popover.Close asChild>
                <Link href="/account">Account and sign out</Link>
              </Popover.Close>
              <Popover.Close asChild>
                <Link href="/login">Practice profiles</Link>
              </Popover.Close>
              <Popover.Close asChild>
                <Link href="/">Public home</Link>
              </Popover.Close>
              <Popover.Close asChild>
                <Link href="/profile">Financial Profile</Link>
              </Popover.Close>
              <Popover.Close asChild>
                <Link href="/settings">Settings</Link>
              </Popover.Close>
            </ToolbarPanel>
          </div>
        </header>
        <main id="workspace-content" tabIndex={-1}>
          {children}
        </main>
      </div>
    </div>
  );
}
