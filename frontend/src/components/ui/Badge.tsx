import type { PropsWithChildren } from "react";
import { cn } from "@/lib/utils";

type Tone = "neutral" | "danger" | "ok" | "warn" | "info";

const tones: Record<Tone, string> = {
  neutral: "bg-white/5 text-ink-muted border-white/10",
  danger: "bg-signal-danger/15 text-signal-danger border-signal-danger/30",
  ok: "bg-signal-ok/15 text-signal-ok border-signal-ok/30",
  warn: "bg-amber-500/15 text-amber-300 border-amber-400/30",
  info: "bg-signal/15 text-signal border-signal/30",
};

export function Badge({
  children,
  tone = "neutral",
  className,
}: PropsWithChildren<{ tone?: Tone; className?: string }>) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded border px-2 py-0.5 text-xs font-medium uppercase tracking-wide",
        tones[tone],
        className,
      )}
    >
      {children}
    </span>
  );
}
