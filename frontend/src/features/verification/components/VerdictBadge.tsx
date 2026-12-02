import { VERDICT_META } from "@/constants/verdicts";
import type { Verdict } from "@/types/api";

export function VerdictBadge({ verdict }: { verdict: Verdict }) {
  const m = VERDICT_META[verdict];
  const Icon = m.icon;
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-md px-2 py-0.5 text-[11px] font-semibold tracking-wide uppercase ring-1 ring-inset ${m.bg} ${m.text} ${m.ring}`}>
      <Icon className="size-3.5" />
      {m.label}
    </span>
  );
}
