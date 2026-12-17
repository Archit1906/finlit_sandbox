"use client";
import { Popover } from "radix-ui";
import { SunMoon } from "lucide-react";
import { ThemeSelect } from "@/components/ui/theme";
export function Appearance() {
  return (
    <Popover.Root>
      <Popover.Trigger aria-label="Appearance" className="appearance-trigger">
        <SunMoon size={19} />
      </Popover.Trigger>
      <Popover.Portal>
        <Popover.Content
          aria-label="Appearance"
          className="appearance-panel"
          sideOffset={12}
          collisionPadding={12}
        >
          <ThemeSelect />
        </Popover.Content>
      </Popover.Portal>
    </Popover.Root>
  );
}
