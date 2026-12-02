import { Binary, Filter, GitCompareArrows, Scale, Split, TriangleAlert } from "lucide-react";
import { VERDICTS, VERDICT_META } from "@/constants/verdicts";

const PIPELINE = [
  { icon: Split, title: "Claim extraction", body: "The answer is split into sentences and clause-level claims. Greetings and questions are skipped." },
  { icon: Filter, title: "Evidence retrieval", body: "Reference sentences are ranked by TF-IDF cosine similarity and weighted term coverage." },
  { icon: GitCompareArrows, title: "Polarity check", body: "Negation words, negating prefixes (non-, un-) and antonym pairs are compared between claim and evidence." },
  { icon: Binary, title: "Numeric check", body: "Durations, business days, money, percentages and dates are normalised (one month = 30 days) and compared." },
  { icon: Scale, title: "Verdict & confidence", body: "Rules combine the signals into a verdict with the evidence and each check that led to it." },
];

export function AboutPage() {
  return (
    <section className="mx-auto max-w-4xl space-y-8">
      <div>
        <p className="label">About</p>
        <h1 className="mt-1 text-2xl font-semibold tracking-tight text-ink-100">Deterministic, explainable answer verification</h1>
        <p className="mt-3 text-[15px] leading-relaxed text-ink-300">
          VeriClaim checks what an AI support assistant said against the policy it was supposed to use. Every verdict is produced by transparent Python rules —
          no LLM, no external API — and comes with the reference sentences and checks behind it.
        </p>
      </div>
      <div className="grid gap-3 sm:grid-cols-2">
        {VERDICTS.map((v) => {
          const m = VERDICT_META[v];
          const Icon = m.icon;
          return (
            <div key={v} className="card flex gap-3 p-4">
              <Icon className={`mt-0.5 size-5 shrink-0 ${m.text}`} />
              <div>
                <p className={`text-sm font-semibold ${m.text}`}>{m.label}</p>
                <p className="mt-1 text-sm text-ink-400">
                  {{
                    SUPPORTED: "The reference contains a sentence that covers the claim, with matching polarity and values.",
                    CONTRADICTED: "A sentence about the same subject states the opposite or a different value.",
                    UNSUPPORTED: "Nothing in the reference addresses the claim. Absence of evidence is not treated as a contradiction.",
                    UNCERTAIN: "The evidence is partial, conditional, or conflicting, so the checker declines to decide.",
                  }[v]}
                </p>
              </div>
            </div>
          );
        })}
      </div>
      <div>
        <p className="label mb-3">Pipeline</p>
        <ol className="space-y-2">
          {PIPELINE.map(({ icon: Icon, title, body }, i) => (
            <li key={title} className="card flex gap-4 p-4">
              <span className="font-mono text-xs text-ink-500">{String(i + 1).padStart(2, "0")}</span>
              <Icon className="size-4 shrink-0 text-accent-300" />
              <div>
                <p className="text-sm font-medium text-ink-100">{title}</p>
                <p className="mt-0.5 text-sm text-ink-400">{body}</p>
              </div>
            </li>
          ))}
        </ol>
      </div>
      <div className="card flex gap-3 border-uncertain/20 p-4">
        <TriangleAlert className="mt-0.5 size-5 shrink-0 text-uncertain" />
        <p className="text-sm leading-relaxed text-ink-300">
          <span className="font-medium text-ink-100">Limitations.</span> Lexical similarity is not entailment. Paraphrases using different vocabulary, complex negation scope and facts that
          span several sentences can be missed. Confidence values are heuristic evidence-strength scores, not calibrated probabilities.
        </p>
      </div>
    </section>
  );
}
