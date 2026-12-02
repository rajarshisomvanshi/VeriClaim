import { useRef, useState } from "react";
import { ArrowRight, ListPlus, Loader2, RotateCcw, ScanSearch, ShieldCheck } from "lucide-react";
import type { ApiStatus } from "@/hooks/useApiStatus";
import type { PublicConfig } from "@/types/api";
import { AnswerPanel } from "./components/AnswerPanel";
import { DocumentPanel } from "./components/DocumentPanel";
import { ResultsView } from "./components/ResultsView";
import type { VerificationState } from "./hooks/useVerification";

const DEFAULT_ACCEPTED = [".txt", ".pdf"];

interface VerifyPageProps {
  verification: VerificationState;
  config: PublicConfig | null;
  status: ApiStatus;
  hasExamples: boolean;
  onBrowseExamples: () => void;
}

export function VerifyPage({ verification: v, config, status, hasExamples, onBrowseExamples }: VerifyPageProps) {
  const [factsOpen, setFactsOpen] = useState(false);
  const resultsRef = useRef<HTMLDivElement>(null);

  const handleVerify = async () => {
    if (await v.verify()) {
      requestAnimationFrame(() => resultsRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }));
    }
  };

  return (
    <div className="space-y-10">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="label">Workspace</p>
          <h1 className="mt-1 text-2xl font-semibold tracking-tight text-ink-100 sm:text-[28px]">Verify an AI answer against your source of truth</h1>
          <p className="mt-2 max-w-2xl text-sm leading-relaxed text-ink-400">
            Each claim in the answer is matched to evidence in the reference and labelled supported, contradicted, unsupported or uncertain — with the reasoning shown.
          </p>
        </div>
        <div className="flex gap-2">
          {hasExamples && (
            <button className="btn-outline" onClick={onBrowseExamples}>
              Load example <ArrowRight className="size-4" />
            </button>
          )}
          <button className="btn-ghost" onClick={v.reset} disabled={!v.hasDocument && !v.hasAnswer && !v.result}>
            <RotateCcw className="size-4" /> Reset
          </button>
        </div>
      </div>

      {v.activeExample && (
        <div className="-mt-6 inline-flex items-center gap-2 rounded-full border border-accent-500/30 bg-accent-500/10 px-3 py-1 text-xs text-accent-300">
          Example loaded: {v.activeExample}
        </div>
      )}

      <div className="grid gap-4 lg:grid-cols-2">
        <DocumentPanel
          text={v.documentText}
          onText={v.setDocumentText}
          file={v.file}
          onFile={v.setFile}
          maxChars={config?.max_document_characters}
          maxUploadMb={config?.max_upload_size_mb}
          accepted={config?.accepted_file_types ?? DEFAULT_ACCEPTED}
        />
        <AnswerPanel text={v.answer} onText={v.setAnswer} maxChars={config?.max_answer_characters} />
      </div>

      <div className="-mt-4 space-y-3">
        <button onClick={() => setFactsOpen((o) => !o)} className="inline-flex items-center gap-1.5 text-xs text-ink-400 hover:text-ink-200" aria-expanded={factsOpen}>
          <ListPlus className="size-3.5" /> {factsOpen ? "Hide" : "Add"} required facts <span className="text-ink-500">(optional · detects omissions)</span>
        </button>
        {factsOpen && (
          <textarea
            value={v.facts}
            onChange={(e) => v.setFacts(e.target.value)}
            rows={3}
            placeholder={"One fact per line, e.g.\nRefunds are processed within 5 business days."}
            className="card w-full resize-y px-4 py-3 text-sm text-ink-100 placeholder:text-ink-500 focus:outline-none"
            aria-label="Required facts"
          />
        )}
        <div className="card flex flex-col items-stretch gap-4 p-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-start gap-3 text-sm">
            <ShieldCheck className="mt-0.5 size-4 shrink-0 text-accent-300" />
            <p className="text-ink-400">
              {v.error ? (
                <span className="text-contradicted" role="alert">{v.error}</span>
              ) : v.tooLong ? (
                <span className="text-contradicted">Input exceeds the configured character limit.</span>
              ) : status === "offline" ? (
                <span className="text-uncertain">The API is offline. Start the backend to verify.</span>
              ) : (
                <>Runs entirely in the VeriClaim Python engine — no LLM, no data leaves your server.</>
              )}
            </p>
          </div>
          <button
            onClick={handleVerify}
            disabled={!v.canVerify}
            className="btn bg-accent-500 px-5 py-2.5 text-white shadow-[0_8px_24px_-10px_rgb(99_102_241/0.9)] hover:bg-accent-600"
          >
            {v.loading ? <Loader2 className="size-4 animate-spin" /> : <ScanSearch className="size-4" />}
            {v.loading ? "Verifying…" : "Verify answer"}
          </button>
        </div>
      </div>

      <div ref={resultsRef} className="scroll-mt-20">
        {v.loading && !v.result && (
          <div className="space-y-3">
            {[0, 1, 2].map((i) => <div key={i} className="card h-28 animate-pulse bg-ink-800/60" />)}
          </div>
        )}
        {v.result ? (
          <div className={v.loading ? "pointer-events-none opacity-50 transition" : "transition"}>
            <ResultsView data={v.result} />
          </div>
        ) : (
          !v.loading && (
            <div className="grid place-items-center rounded-xl border border-dashed border-ink-700 px-6 py-14 text-center">
              <ScanSearch className="size-7 text-ink-500" />
              <p className="mt-3 text-sm font-medium text-ink-200">No verification yet</p>
              <p className="mt-1 max-w-sm text-sm text-ink-400">Add a reference document and an AI answer, then run Verify. Results appear here, problems first.</p>
            </div>
          )
        )}
      </div>
    </div>
  );
}
