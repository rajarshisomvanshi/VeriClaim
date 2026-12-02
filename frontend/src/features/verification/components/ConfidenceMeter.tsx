import { motion } from "framer-motion";
import { VERDICT_META } from "@/constants/verdicts";
import type { Verdict } from "@/types/api";

export function ConfidenceMeter({ value, verdict }: { value: number; verdict: Verdict }) {
  return (
    <div className="flex items-center gap-2" title="Heuristic evidence strength, not a calibrated probability">
      <div className="h-1.5 w-20 overflow-hidden rounded-full bg-ink-700">
        <motion.div className={`h-full rounded-full ${VERDICT_META[verdict].bar}`} initial={{ width: 0 }} animate={{ width: `${value * 100}%` }} transition={{ duration: 0.5, ease: "easeOut" }} />
      </div>
      <span className="font-mono text-xs tabular-nums text-ink-300">{Math.round(value * 100)}%</span>
    </div>
  );
}
