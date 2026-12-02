/** Typed VeriClaim API endpoints. */

import type { ExampleCase, HealthResponse, PublicConfig, VerifyResponse } from "@/types/api";
import { request } from "./client";

export const api = {
  health: () => request<HealthResponse>("/health"),
  config: () => request<PublicConfig>("/config"),
  examples: () => request<ExampleCase[]>("/examples"),
  verifyText: (document: string, answer: string, requiredFacts: string[], documentName?: string) =>
    request<VerifyResponse>("/verify", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ document, answer, required_facts: requiredFacts, document_name: documentName }),
    }),
  verifyFile: (file: File, answer: string, requiredFacts: string[]) => {
    const form = new FormData();
    form.append("file", file);
    form.append("answer", answer);
    form.append("required_facts", requiredFacts.join("\n"));
    return request<VerifyResponse>("/verify", { method: "POST", body: form });
  },
};
