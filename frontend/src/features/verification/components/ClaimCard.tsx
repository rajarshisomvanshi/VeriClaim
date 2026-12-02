import { useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { Check as CheckIcon, ChevronDown, CircleDot, Quote, X } from "lucide-react";
import { VERDICT_META } from "@/constants/verdicts";
import type { Check, ClaimResult } from "@/types/api";
import { ConfidenceMeter } from "./ConfidenceMeter";
import { VerdictBadge } from "./VerdictBadge";

const CHECK_STYLE: Record<Check["status"], string> = {
  pass: "text-supported",
  fail: "text-contradicted",
  warn: "text-uncertain",
  info: "text-ink-400",
};

export function ClaimCard({ result, index }: { result: ClaimResult; index: number }) {
  const [open, setOpen] = useState(result.verdict !== "SUPPORTED");
  const meta = VERDICT_META[result.verdict];

  return (
    <motion.article
      layout
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0 }}
      transition={{ duration: 0.2, delay: Math.min(index * 0.04, 0.3) }}
      className="card relative overflow-hidden"
    >
      <span className={`absolute inset-y-0 left-0 w-[3px] ${meta.bar}`} aria-hidden />
      <div className="p-4 pl-5 sm:p-5 sm:pl-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <span className="font-mono text-[11px] text-ink-500">#{String(index + 1).padStart(2, "0")}</span>
            <VerdictBadge verdict={result.verdict} />
            {result.off_topic && <span className="rounded-md bg-ink-700 px-1.5 py-0.5 text-[10px] font-medium uppercase tracking-wide text-ink-300">Off-topic</span>}
          </div>
          <ConfidenceMeter value={result.confidence} verdict={result.verdict} />
        </div>
        <p className="mt-3 text-[15px] leading-relaxed text-ink-100">{result.claim}</p>
        <p className="mt-2 text-sm leading-relaxed text-ink-300">{result.explanation}</p>

        <button
          onClick={() => setOpen((o) => !o)}
          className="mt-3 inline-flex items-center gap-1.5 text-xs font-medium text-accent-300 hover:text-accent-400"
          aria-expanded={open}
        >
          <ChevronDown className={`size-3.5 transition-transform ${open ? "rotate-180" : ""}`} />
          {open ? "Hide" : "Show"} evidence & checks
          <span className="text-ink-500">({result.evidence.length} sentence{result.evidence.length === 1 ? "" : "s"})</span>
        </button>

        <AnimatePresence initial={false}>
          {open && (
            <motion.div initial={{ height: 0, opacity: 0 }} animate={{ height: "auto", opacity: 1 }} exit={{ height: 0, opacity: 0 }} transition={{ duration: 0.2 }} className="overflow-hidden">
              <div className="mt-3 grid gap-3 lg:grid-cols-[1.4fr_1fr]">
                <div>
                  <p className="label mb-2">Evidence from reference</p>
                  {result.evidence_details.length ? (
                    <ul className="space-y-2">
                      {result.evidence_details.map((e) => (
                        <li key={e.text} className="rounded-lg border border-ink-700 bg-ink-900/60 p-3">
                          <div className="flex gap-2">
                            <Quote className="mt-0.5 size-3.5 shrink-0 text-ink-500" />
                            <p className="text-[13px] leading-relaxed text-ink-200">{e.text}</p>
                          </div>
                          <div className="mt-2 flex gap-4 pl-5.5 font-mono text-[11px] text-ink-500">
                            <span>similarity {e.similarity.toFixed(2)}</span>
                            <span>term coverage {Math.round(e.term_coverage * 100)}%</span>
                          </div>
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="rounded-lg border border-dashed border-ink-700 p-3 text-[13px] text-ink-400">No relevant sentence exists in the reference document.</p>
                  )}
                </div>
                <div>
                  <p className="label mb-2">Checks performed</p>
                  <ul className="space-y-1.5">
                    {result.checks.map((c, i) => (
                      <li key={i} className="flex gap-2 text-[13px] leading-snug">
                        {c.status === "pass" ? <CheckIcon className={`mt-0.5 size-3.5 shrink-0 ${CHECK_STYLE[c.status]}`} /> : c.status === "fail" ? <X className={`mt-0.5 size-3.5 shrink-0 ${CHECK_STYLE[c.status]}`} /> : <CircleDot className={`mt-0.5 size-3.5 shrink-0 ${CHECK_STYLE[c.status]}`} />}
                        <span className="text-ink-300">
                          <span className="font-medium capitalize text-ink-200">{c.name}:</span> {c.detail}
                        </span>
                      </li>
                    ))}
                  </ul>
                </div>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </motion.article>
  );
}
