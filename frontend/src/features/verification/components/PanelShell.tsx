import type { ReactNode } from "react";


export function PanelShell({ step, title, icon, actions, footer, children }: { step: string; title: string; icon: ReactNode; actions?: ReactNode; footer: ReactNode; children: ReactNode }) {
  return (
    <section className="card flex min-h-[340px] flex-col overflow-hidden">
      <header className="flex items-center justify-between gap-2 border-b border-ink-700/70 px-4 py-2.5">
        <div className="flex min-w-0 items-center gap-2.5">
          <span className="font-mono text-[11px] text-ink-500">{step}</span>
          <span className="text-ink-400">{icon}</span>
          <h2 className="truncate text-sm font-medium text-ink-100">{title}</h2>
        </div>
        <div className="flex items-center gap-1">{actions}</div>
      </header>
      <div className="relative flex flex-1 flex-col">{children}</div>
      <footer className="flex items-center justify-between gap-2 border-t border-ink-700/70 px-4 py-2 text-xs text-ink-400">{footer}</footer>
    </section>
  );
}

export function CharCount({ value, max }: { value: number; max?: number }) {
  const over = max !== undefined && value > max;
  return (
    <span className={`shrink-0 font-mono tabular-nums ${over ? "text-contradicted" : ""}`}>
      {value.toLocaleString()}
      {max ? ` / ${max.toLocaleString()}` : ""} chars
    </span>
  );
}

export const textareaClass =
  "min-h-[260px] flex-1 resize-none bg-transparent px-4 py-3.5 text-[14px] leading-relaxed text-ink-100 placeholder:text-ink-500 focus:outline-none";
