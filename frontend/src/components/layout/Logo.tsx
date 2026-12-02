export function Logo() {
  return (
    <div className="flex items-center gap-2.5">
      <div className="grid size-8 place-items-center rounded-lg bg-gradient-to-br from-accent-400 to-accent-600 shadow-[0_6px_20px_-6px_rgb(99_102_241/0.7)]">
        <svg viewBox="0 0 24 24" className="size-[18px]" fill="none" stroke="white" strokeWidth={2.6} strokeLinecap="round" strokeLinejoin="round" aria-hidden>
          <path d="M5 12.5l4.5 4.5L19 7.5" />
        </svg>
      </div>
      <span className="text-[15px] font-semibold tracking-tight text-ink-100">
        Veri<span className="text-accent-300">Claim</span>
      </span>
    </div>
  );
}
