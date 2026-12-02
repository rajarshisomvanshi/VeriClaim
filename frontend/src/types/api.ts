export type Verdict = "SUPPORTED" | "CONTRADICTED" | "UNSUPPORTED" | "UNCERTAIN";

export interface EvidenceItem {
  text: string;
  similarity: number;
  term_coverage: number;
}

export interface Check {
  name: string;
  status: "pass" | "fail" | "warn" | "info";
  detail: string;
}

export interface ClaimResult {
  claim: string;
  verdict: Verdict;
  confidence: number;
  evidence: string[];
  evidence_details: EvidenceItem[];
  explanation: string;
  similarity: number | null;
  off_topic: boolean;
  checks: Check[];
}

export interface MissingFact {
  fact: string;
  covered: boolean;
  matched_claim: string | null;
}

export interface VerifyResponse {
  document_name: string;
  total_claims: number;
  summary: { supported: number; contradicted: number; unsupported: number; uncertain: number };
  results: ClaimResult[];
  missing_facts: MissingFact[];
  disclaimer: string;
}

export interface ExampleCase {
  id: string;
  name: string;
  description: string;
  document: string;
  answer: string;
  expected: Verdict[];
  expected_outcome: string;
}

export interface PublicConfig {
  app_name: string;
  version: string;
  max_upload_size_mb: number;
  max_document_characters: number;
  max_answer_characters: number;
  accepted_file_types: string[];
}

export interface HealthResponse {
  status: string;
  app_name: string;
  version: string;
  environment: string;
}
