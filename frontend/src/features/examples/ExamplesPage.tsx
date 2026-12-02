import { motion } from "framer-motion";
import { ArrowRight, FlaskConical } from "lucide-react";
import type { ExampleCase } from "@/types/api";
import { VERDICT_META } from "@/constants/verdicts";

export function ExamplesPage({ examples, loading, error, onLoad }: { examples: ExampleCase[]; loading: boolean; error: string | null; onLoad: (e: ExampleCase) => void }) {
  return (
    <section className="space-y-6">
      <div>
        <p className="label">Example cases</p>
        <h1 className="mt-1 text-2xl font-semibold tracking-tight text-ink-100">Try a built-in scenario</h1>
        <p className="mt-2 max-w-2xl text-sm text-ink-400">Each example loads a reference policy and an AI answer into the workspace. They double as the backend's automated test fixtures.</p>
      </div>
      {loading && (
        <div className="grid gap-4 lg:grid-cols-3">
          {[0, 1, 2].map((i) => <div key={i} className="card h-72 animate-pulse bg-ink-800/60" />)}
        </div>
      )}
      {error && <p className="card border-contradicted/30 p-4 text-sm text-contradicted">{error}</p>}
      <div className="grid gap-4 lg:grid-cols-3">
        {examples.map((ex, i) => (
          <motion.article key={ex.id} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.05 }} className="card flex flex-col p-5">
            <div className="flex items-center gap-2 text-ink-400">
              <FlaskConical className="size-4" />
              <span className="font-mono text-[11px]">EXAMPLE {i + 1}</span>
            </div>
            <h2 className="mt-2 text-base font-semibold text-ink-100">{ex.name}</h2>
            <p className="mt-1 text-sm leading-relaxed text-ink-400">{ex.description}</p>
            <dl className="mt-4 space-y-3 text-[13px]">
              <div>
                <dt className="label mb-1">Reference</dt>
                <dd className="rounded-md border border-ink-700 bg-ink-900/60 p-2.5 leading-relaxed text-ink-300">{ex.document}</dd>
              </div>
              <div>
                <dt className="label mb-1">AI answer</dt>
                <dd className="rounded-md border border-ink-700 bg-ink-900/60 p-2.5 leading-relaxed text-ink-300">{ex.answer}</dd>
              </div>
              <div>
                <dt className="label mb-1.5">Expected</dt>
                <dd className="flex flex-wrap gap-1.5">
                  {ex.expected.map((v, j) => (
                    <span key={j} className={`rounded px-1.5 py-0.5 text-[11px] font-semibold ${VERDICT_META[v].bg} ${VERDICT_META[v].text}`}>{VERDICT_META[v].label}</span>
                  ))}
                </dd>
              </div>
            </dl>
            <button onClick={() => onLoad(ex)} className="btn-outline mt-5 w-full justify-between group">
              Load into workspace <ArrowRight className="size-4 transition group-hover:translate-x-0.5" />
            </button>
          </motion.article>
        ))}
      </div>
    </section>
  );
}
