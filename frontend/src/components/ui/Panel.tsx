import type { PropsWithChildren, ReactNode } from "react";
import { cn } from "@/lib/utils";

export function Panel({
  children,
  className,
  title,
  actions,
}: PropsWithChildren<{
  className?: string;
  title?: string;
  actions?: ReactNode;
}>) {
  return (
    <section
      className={cn(
        "rounded-lg border border-white/10 bg-canvas-elevated/80 p-4 shadow-sm backdrop-blur",
        className,
      )}
    >
      {(title || actions) && (
        <header className="mb-3 flex items-center justify-between gap-3">
          {title ? <h2 className="text-sm font-semibold text-ink">{title}</h2> : <span />}
          {actions}
        </header>
      )}
      {children}
    </section>
  );
}
