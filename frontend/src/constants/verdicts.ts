import { AlertTriangle, CircleHelp, CircleSlash, ShieldCheck, type LucideIcon } from "lucide-react";
import type { Verdict } from "@/types/api";

export const VERDICTS: Verdict[] = ["SUPPORTED", "CONTRADICTED", "UNSUPPORTED", "UNCERTAIN"];

export const VERDICT_META: Record<Verdict, { label: string; icon: LucideIcon; text: string; bg: string; ring: string; bar: string; hint: string }> = {
  SUPPORTED: { label: "Supported", icon: ShieldCheck, text: "text-supported", bg: "bg-supported/10", ring: "ring-supported/25", bar: "bg-supported", hint: "Backed by the reference" },
  CONTRADICTED: { label: "Contradicted", icon: AlertTriangle, text: "text-contradicted", bg: "bg-contradicted/10", ring: "ring-contradicted/25", bar: "bg-contradicted", hint: "Reference says otherwise" },
  UNSUPPORTED: { label: "Unsupported", icon: CircleSlash, text: "text-unsupported", bg: "bg-unsupported/10", ring: "ring-unsupported/25", bar: "bg-unsupported", hint: "No evidence found" },
  UNCERTAIN: { label: "Uncertain", icon: CircleHelp, text: "text-uncertain", bg: "bg-uncertain/10", ring: "ring-uncertain/25", bar: "bg-uncertain", hint: "Ambiguous or partial" },
};

// Problems first, so risky statements surface at the top.
export const VERDICT_PRIORITY: Record<Verdict, number> = { CONTRADICTED: 0, UNSUPPORTED: 1, UNCERTAIN: 2, SUPPORTED: 3 };
