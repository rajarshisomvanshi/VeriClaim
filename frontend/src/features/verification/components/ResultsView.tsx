import { useMemo, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { Check as CheckIcon, ClipboardCopy, Download, FileSearch, ListChecks, X } from "lucide-react";
import { useToast } from "@/components/ui/toast-context";
import { VERDICTS, VERDICT_META, VERDICT_PRIORITY } from "@/constants/verdicts";
import type { Verdict, VerifyResponse } from "@/types/api";
import { ClaimCard } from "./ClaimCard";

type Filter = "ALL" | Verdict;

export function ResultsView({ data }: { data: VerifyResponse }) {
  const [filter, setFilter] = useState<Filter>("ALL");
  const toast = useToast();
  const counts: Record<Verdict, number> = {
    SUPPORTED: data.summary.supported,
    CONTRADICTED: data.summary.contradicted,
    UNSUPPORTED: data.summary.unsupported,
    UNCERTAIN: data.summary.uncertain,
  };
  const problems = counts.CONTRADICTED + counts.UNSUPPORTED;

  const visible = useMemo(
    () =>
      data.results
        .map((r, i) => ({ r, i }))
        .filter(({ r }) => filter === "ALL" || r.verdict === filter)
        .sort((a, b) => VERDICT_PRIORITY[a.r.verdict] - VERDICT_PRIORITY[b.r.verdict] || a.i - b.i),
    [data, filter],
  );

  const json = () => JSON.stringify(data, null, 2);
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(json());
      toast("success", "JSON copied to clipboard");
    } catch {
      toast("error", "Copy failed", "Clipboard access was blocked by the browser.");
    }
  };
  const download = () => {
    const url = URL.createObjectURL(new Blob([json()], { type: "application/json" }));
    const a = Object.assign(document.createElement("a"), { href: url, download: `vericlaim-${Date.now()}.json` });
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <motion.section id="results" initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.25 }} className="space-y-5" aria-label="Verification results">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="label">Verification report</p>
          <h2 className="mt-1 text-xl font-semibold tracking-tight text-ink-100">
            {problems === 0 && counts.UNCERTAIN === 0 ? "Every claim is backed by the reference" : problems > 0 ? `${problems} problematic claim${problems === 1 ? "" : "s"} found` : "Some claims need review"}
          </h2>
          <p className="mt-1 flex items-center gap-1.5 text-sm text-ink-400">
            <FileSearch className="size-3.5" /> {data.document_name}
          </p>
        </div>
        <div className="flex gap-2">
          <button className="btn-outline" onClick={copy}>
            <ClipboardCopy className="size-4" /> Copy JSON
          </button>
          <button className="btn-outline" onClick={download}>
            <Download className="size-4" /> <span className="hidden sm:inline">Download</span>
          </button>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
        <div className="card col-span-2 p-4 sm:col-span-1">
          <p className="label">Total claims</p>
          <p className="mt-2 text-3xl font-semibold tabular-nums text-ink-100">{data.total_claims}</p>
          <div className="mt-3 flex h-1.5 overflow-hidden rounded-full bg-ink-700">
            {VERDICTS.map((v) => counts[v] > 0 && <div key={v} className={VERDICT_META[v].bar} style={{ width: `${(counts[v] / Math.max(data.total_claims, 1)) * 100}%` }} />)}
          </div>
        </div>
        {VERDICTS.map((v) => {
          const m = VERDICT_META[v];
          const Icon = m.icon;
          return (
            <button key={v} onClick={() => setFilter(filter === v ? "ALL" : v)} className={`card p-4 text-left transition hover:border-ink-500 ${filter === v ? "border-ink-400" : ""}`} aria-pressed={filter === v}>
              <div className="flex items-center justify-between">
                <p className="label">{m.label}</p>
                <Icon className={`size-4 ${m.text}`} />
              </div>
              <p className={`mt-2 text-3xl font-semibold tabular-nums ${counts[v] ? m.text : "text-ink-500"}`}>{counts[v]}</p>
              <p className="mt-1 text-xs text-ink-400">{m.hint}</p>
            </button>
          );
        })}
      </div>

      <div className="flex gap-1 overflow-x-auto rounded-lg border border-ink-700 bg-ink-850 p-1" role="tablist" aria-label="Filter by verdict">
        {(["ALL", ...VERDICTS] as Filter[]).map((f) => (
          <button
            key={f}
            role="tab"
            aria-selected={filter === f}
            onClick={() => setFilter(f)}
            className={`btn shrink-0 px-3 py-1.5 text-xs ${filter === f ? "bg-ink-700 text-ink-100" : "text-ink-400 hover:text-ink-200"}`}
          >
            {f === "ALL" ? "All" : VERDICT_META[f].label}
            <span className="font-mono text-ink-500">{f === "ALL" ? data.total_claims : counts[f]}</span>
          </button>
        ))}
      </div>

      {data.total_claims === 0 ? (
        <div className="card grid place-items-center gap-2 p-10 text-center">
          <ListChecks className="size-6 text-ink-500" />
          <p className="text-sm text-ink-200">No factual claims were found in the answer.</p>
          <p className="max-w-md text-xs text-ink-400">Greetings, questions and very short fragments are skipped. Try an answer with complete factual sentences.</p>
        </div>
      ) : (
        <div className="space-y-3">
          <AnimatePresence mode="popLayout">
            {visible.map(({ r, i }) => (
              <ClaimCard key={`${i}-${r.claim}`} result={r} index={i} />
            ))}
          </AnimatePresence>
          {visible.length === 0 && <p className="card p-6 text-center text-sm text-ink-400">No claims with this verdict.</p>}
        </div>
      )}

      {data.missing_facts.length > 0 && (
        <div className="card p-4 sm:p-5">
          <p className="label">Required facts</p>
          <ul className="mt-3 space-y-2">
            {data.missing_facts.map((m) => (
              <li key={m.fact} className="flex items-start gap-2 text-sm">
                {m.covered ? <CheckIcon className="mt-0.5 size-4 shrink-0 text-supported" /> : <X className="mt-0.5 size-4 shrink-0 text-unsupported" />}
                <span className="text-ink-200">
                  {m.fact} <span className="text-ink-500">— {m.covered ? "mentioned in answer" : "omitted from answer (an omission, not a false claim)"}</span>
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}

      <p className="text-xs leading-relaxed text-ink-500">{data.disclaimer}</p>
    </motion.section>
  );
}
