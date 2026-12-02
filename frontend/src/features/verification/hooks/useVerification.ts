import { useCallback, useState } from "react";
import { useToast } from "@/components/ui/toast-context";
import { ApiError, api } from "@/lib/api";
import { pluralize } from "@/lib/format";
import type { ExampleCase, PublicConfig, VerifyResponse } from "@/types/api";

/** Workspace state and actions for the verification screen. Presentation only — verdicts come from the API. */
export function useVerification(config: PublicConfig | null) {
  const toast = useToast();
  const [documentText, setDocumentTextRaw] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [answer, setAnswerRaw] = useState("");
  const [facts, setFacts] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<VerifyResponse | null>(null);
  const [activeExample, setActiveExample] = useState<string | null>(null);

  const hasDocument = Boolean(file) || documentText.trim().length > 0;
  const hasAnswer = answer.trim().length > 0;
  const tooLong = Boolean(
    config && (documentText.length > config.max_document_characters || answer.length > config.max_answer_characters),
  );
  const canVerify = hasDocument && hasAnswer && !loading && !tooLong;

  // Editing the inputs means they no longer match a built-in example.
  const setDocumentText = (value: string) => (setDocumentTextRaw(value), setActiveExample(null));
  const setAnswer = (value: string) => (setAnswerRaw(value), setActiveExample(null));

  const verify = async (): Promise<boolean> => {
    if (!hasDocument || !hasAnswer) {
      setError(!hasDocument ? "Add a reference document (paste text or upload a file)." : "Add the AI-generated answer to verify.");
      return false;
    }
    setLoading(true);
    setError(null);
    const requiredFacts = facts.split("\n").map((f) => f.trim()).filter(Boolean);
    try {
      const data = file
        ? await api.verifyFile(file, answer, requiredFacts)
        : await api.verifyText(documentText, answer, requiredFacts, activeExample ?? undefined);
      setResult(data);
      toast("success", "Verification complete", `${pluralize(data.total_claims, "claim")} checked`);
      return true;
    } catch (e) {
      const message = e instanceof ApiError ? e.message : "Unexpected error while verifying.";
      setError(message);
      toast("error", "Verification failed", message);
      return false;
    } finally {
      setLoading(false);
    }
  };

  const reset = () => {
    setDocumentTextRaw("");
    setFile(null);
    setAnswerRaw("");
    setFacts("");
    setResult(null);
    setError(null);
    setActiveExample(null);
    toast("info", "Workspace reset");
  };

  const loadExample = useCallback(
    (example: ExampleCase) => {
      setFile(null);
      setDocumentTextRaw(example.document);
      setAnswerRaw(example.answer);
      setResult(null);
      setError(null);
      setActiveExample(example.name);
      toast("info", `Loaded “${example.name}”`, example.expected_outcome);
    },
    [toast],
  );

  return {
    documentText, setDocumentText, file, setFile, answer, setAnswer, facts, setFacts,
    loading, error, result, activeExample, hasDocument, hasAnswer, tooLong, canVerify,
    verify, reset, loadExample,
  };
}

export type VerificationState = ReturnType<typeof useVerification>;
