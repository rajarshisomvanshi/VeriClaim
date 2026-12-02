import { ClipboardPaste, Sparkles, Trash2 } from "lucide-react";
import { useToast } from "@/components/ui/toast-context";
import { CharCount, PanelShell, textareaClass } from "./PanelShell";

export function AnswerPanel({ text, onText, maxChars }: { text: string; onText: (v: string) => void; maxChars?: number }) {
  const toast = useToast();
  const paste = async () => {
    try {
      const clip = await navigator.clipboard.readText();
      if (!clip) return toast("info", "Clipboard is empty");
      onText(clip);
    } catch {
      toast("error", "Clipboard unavailable", "Your browser blocked clipboard access. Paste with Ctrl/⌘+V instead.");
    }
  };
  return (
    <PanelShell
      step="02"
      title="AI-generated answer"
      icon={<Sparkles className="size-4" />}
      actions={
        <>
          <button className="btn-ghost px-2 py-1 text-xs" onClick={paste}>
            <ClipboardPaste className="size-3.5" /> Paste
          </button>
          <button className="btn-ghost px-2 py-1 text-xs" onClick={() => onText("")} disabled={!text} aria-label="Clear AI answer">
            <Trash2 className="size-3.5" /> Clear
          </button>
        </>
      }
      footer={
        <>
          <span className="truncate">Each sentence is checked as a separate claim</span>
          <CharCount value={text.length} max={maxChars} />
        </>
      }
    >
      <textarea
        value={text}
        onChange={(e) => onText(e.target.value)}
        placeholder="Paste the assistant's answer here…"
        className={textareaClass}
        aria-label="AI-generated answer"
        spellCheck={false}
      />
    </PanelShell>
  );
}
