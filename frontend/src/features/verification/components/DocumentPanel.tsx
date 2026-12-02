import { useRef, useState, type DragEvent } from "react";
import { motion } from "framer-motion";
import { FileText, FileUp, Trash2, X } from "lucide-react";
import { useToast } from "@/components/ui/toast-context";
import { formatBytes } from "@/lib/format";
import { CharCount, PanelShell, textareaClass } from "./PanelShell";

interface DocumentPanelProps {
  text: string;
  onText: (v: string) => void;
  file: File | null;
  onFile: (f: File | null) => void;
  maxChars?: number;
  maxUploadMb?: number;
  accepted: string[];
}

export function DocumentPanel({ text, onText, file, onFile, maxChars, maxUploadMb, accepted }: DocumentPanelProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);
  const toast = useToast();

  const accept = (candidate: File | undefined) => {
    if (!candidate) return;
    const ext = candidate.name.slice(candidate.name.lastIndexOf(".")).toLowerCase();
    if (!accepted.includes(ext)) return toast("error", "Unsupported file type", `Upload ${accepted.join(" or ")} files only.`);
    if (maxUploadMb && candidate.size > maxUploadMb * 1_048_576) return toast("error", "File too large", `The limit is ${maxUploadMb} MB.`);
    onFile(candidate);
    toast("success", "Document attached", candidate.name);
  };

  const onDrop = (event: DragEvent) => {
    event.preventDefault();
    setDragging(false);
    accept(event.dataTransfer.files?.[0]);
  };

  return (
    <PanelShell
      step="01"
      title="Reference document"
      icon={<FileText className="size-4" />}
      actions={
        <>
          <input ref={inputRef} type="file" accept={accepted.join(",")} className="hidden" onChange={(e) => (accept(e.target.files?.[0]), (e.target.value = ""))} />
          <button className="btn-ghost px-2 py-1 text-xs" onClick={() => inputRef.current?.click()}>
            <FileUp className="size-3.5" /> Upload<span className="hidden sm:inline"> TXT/PDF</span>
          </button>
          <button className="btn-ghost px-2 py-1 text-xs" onClick={() => (onFile(null), onText(""))} disabled={!text && !file} aria-label="Clear reference document">
            <Trash2 className="size-3.5" /> Clear
          </button>
        </>
      }
      footer={
        <>
          <span className="truncate">{file ? "Uploaded file — text is extracted on the server" : "Paste policy text or drop a .txt / .pdf file"}</span>
          {file ? <span className="font-mono">{formatBytes(file.size)}</span> : <CharCount value={text.length} max={maxChars} />}
        </>
      }
    >
      <div onDragOver={(e) => (e.preventDefault(), setDragging(true))} onDragLeave={() => setDragging(false)} onDrop={onDrop} className="flex flex-1 flex-col">
        {file ? (
          <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="flex flex-1 flex-col items-center justify-center gap-4 p-6">
            <div className="flex w-full max-w-sm items-center gap-3 rounded-lg border border-ink-600 bg-ink-800 p-3">
              <div className="grid size-10 shrink-0 place-items-center rounded-md bg-accent-500/15 font-mono text-[10px] font-bold uppercase text-accent-300">
                {file.name.split(".").pop()}
              </div>
              <div className="min-w-0 flex-1">
                <p className="truncate text-sm font-medium text-ink-100">{file.name}</p>
                <p className="text-xs text-supported">Ready to verify · {formatBytes(file.size)}</p>
              </div>
              <button className="btn-ghost p-1.5" onClick={() => onFile(null)} aria-label="Remove file">
                <X className="size-4" />
              </button>
            </div>
            <button className="text-xs text-ink-400 underline-offset-4 hover:text-ink-200 hover:underline" onClick={() => onFile(null)}>
              Paste text instead
            </button>
          </motion.div>
        ) : (
          <textarea
            value={text}
            onChange={(e) => onText(e.target.value)}
            placeholder={"e.g. Customers can request refunds within 30 days of purchase.\nRefunds are processed within 5 business days."}
            className={textareaClass}
            aria-label="Reference document text"
            spellCheck={false}
          />
        )}
        {dragging && (
          <div className="pointer-events-none absolute inset-2 grid place-items-center rounded-lg border-2 border-dashed border-accent-400/70 bg-ink-900/85 text-sm text-accent-300">
            Drop to attach document
          </div>
        )}
      </div>
    </PanelShell>
  );
}
