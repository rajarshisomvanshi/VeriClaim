import { useCallback, useMemo, useState, type ReactNode } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { CheckCircle2, Info, X, XCircle } from "lucide-react";

import { ToastContext, type Tone } from "./toast-context";

interface Toast { id: number; tone: Tone; title: string; message?: string }

const ICONS = { success: CheckCircle2, error: XCircle, info: Info };
const TONES = { success: "text-supported", error: "text-contradicted", info: "text-accent-300" };

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<Toast[]>([]);
  const dismiss = useCallback((id: number) => setToasts((all) => all.filter((t) => t.id !== id)), []);
  const push = useCallback(
    (tone: Tone, title: string, message?: string) => {
      const id = Date.now() + Math.random();
      setToasts((all) => [...all.slice(-2), { id, tone, title, message }]);
      window.setTimeout(() => dismiss(id), tone === "error" ? 6000 : 3500);
    },
    [dismiss],
  );
  const value = useMemo(() => push, [push]);

  return (
    <ToastContext.Provider value={value}>
      {children}
      <div aria-live="polite" className="pointer-events-none fixed inset-x-4 bottom-4 z-50 flex flex-col items-end gap-2 sm:inset-x-auto sm:right-6 sm:bottom-6">
        <AnimatePresence initial={false}>
          {toasts.map((toast, i) => {
            const Icon = ICONS[toast.tone];
            return (
              <motion.div
                key={toast.id}
                layout
                initial={{ opacity: 0, y: 12, scale: 0.98 }}
                animate={{ opacity: 1, y: 0, scale: 1 }}
                exit={{ opacity: 0, x: 24 }}
                transition={{ duration: 0.18 }}
                className={`card pointer-events-auto w-full max-w-sm items-start gap-3 border-ink-600 bg-ink-800 p-3.5 ${i < toasts.length - 1 ? "hidden sm:flex" : "flex"}`}
                role="status"
              >
                <Icon className={`mt-0.5 size-4 shrink-0 ${TONES[toast.tone]}`} />
                <div className="min-w-0 flex-1">
                  <p className="text-sm font-medium text-ink-100">{toast.title}</p>
                  {toast.message && <p className="mt-0.5 text-[13px] leading-snug text-ink-300">{toast.message}</p>}
                </div>
                <button onClick={() => dismiss(toast.id)} className="text-ink-400 hover:text-ink-200" aria-label="Dismiss notification">
                  <X className="size-4" />
                </button>
              </motion.div>
            );
          })}
        </AnimatePresence>
      </div>
    </ToastContext.Provider>
  );
}
