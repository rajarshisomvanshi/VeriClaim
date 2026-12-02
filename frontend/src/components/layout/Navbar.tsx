import { useState } from "react";
import { BookOpen, LayoutGrid, Menu, ScanSearch, X } from "lucide-react";
import type { ApiStatus } from "@/hooks/useApiStatus";
import { Logo } from "./Logo";

export type Tab = "verify" | "examples" | "about";

const TABS: { id: Tab; label: string; icon: typeof ScanSearch }[] = [
  { id: "verify", label: "Verify", icon: ScanSearch },
  { id: "examples", label: "Examples", icon: LayoutGrid },
  { id: "about", label: "About", icon: BookOpen },
];

const STATUS = {
  checking: { dot: "bg-ink-400", text: "Checking API" },
  online: { dot: "bg-supported", text: "API online" },
  offline: { dot: "bg-contradicted", text: "API offline" },
};


export function Navbar({ tab, onTab, status, version }: { tab: Tab; onTab: (t: Tab) => void; status: ApiStatus; version?: string }) {
  const [open, setOpen] = useState(false);
  const s = STATUS[status];

  const statusPill = (
    <div className="flex items-center gap-2 rounded-full border border-ink-700 bg-ink-850 px-2.5 py-1 text-xs text-ink-300" title={version ? `Backend v${version}` : undefined}>
      <span className="relative flex size-2">
        {status === "online" && <span className="absolute inline-flex size-full animate-ping rounded-full bg-supported opacity-40" />}
        <span className={`relative inline-flex size-2 rounded-full ${s.dot}`} />
      </span>
      {s.text}
      {version && status === "online" && <span className="font-mono text-ink-500">v{version}</span>}
    </div>
  );

  return (
    <header className="sticky top-0 z-40 border-b border-ink-700/70 bg-ink-900/80 backdrop-blur-md">
      <div className="mx-auto flex h-14 max-w-7xl items-center justify-between px-4 sm:px-6">
        <button onClick={() => onTab("verify")} aria-label="VeriClaim home">
          <Logo />
        </button>
        <nav className="hidden items-center gap-1 md:flex" aria-label="Main">
          {TABS.map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              onClick={() => onTab(id)}
              aria-current={tab === id ? "page" : undefined}
              className={`btn ${tab === id ? "bg-ink-700/70 text-ink-100" : "text-ink-400 hover:text-ink-100"}`}
            >
              <Icon className="size-4" />
              {label}
            </button>
          ))}
        </nav>
        <div className="hidden md:block">{statusPill}</div>
        <button className="btn-ghost md:hidden" onClick={() => setOpen((o) => !o)} aria-label="Toggle menu" aria-expanded={open}>
          {open ? <X className="size-5" /> : <Menu className="size-5" />}
        </button>
      </div>
      {open && (
        <div className="border-t border-ink-700/70 px-4 py-3 md:hidden">
          <nav className="flex flex-col gap-1" aria-label="Mobile">
            {TABS.map(({ id, label, icon: Icon }) => (
              <button
                key={id}
                onClick={() => (onTab(id), setOpen(false))}
                className={`btn justify-start ${tab === id ? "bg-ink-700/70 text-ink-100" : "text-ink-300"}`}
              >
                <Icon className="size-4" />
                {label}
              </button>
            ))}
          </nav>
          <div className="mt-3">{statusPill}</div>
        </div>
      )}
    </header>
  );
}
