/**
 * The status vocabulary and its visual mapping.
 *
 * Every status in the application resolves through this file. Two rules it
 * enforces:
 *
 * 1. **Never colour alone.** Each tone carries a text label and a glyph, so the
 *    distinction survives greyscale, colour blindness, and a screen reader.
 * 2. **Distinctions are preserved.** `NOT_CONFIGURED` and `BLOCKED_BY_POLICY`
 *    are different tones with different words, because they lead an operator to
 *    different actions.
 */

export type Tone = "neutral" | "info" | "success" | "warning" | "critical" | "synthetic" | "action";

export interface ToneStyle {
  /** Background, text, and border classes for a badge or chip. */
  chip: string;
  /** Text-only class, for inline emphasis inside prose. */
  text: string;
  /** Border-left accent, for a panel that carries the status. */
  accent: string;
  /** Rendered before the label; the text label always accompanies it. */
  glyph: string;
}

export const TONE_STYLES: Record<Tone, ToneStyle> = {
  neutral: {
    chip: "bg-muted-subtle text-muted border-muted/25",
    text: "text-muted",
    accent: "border-l-muted",
    glyph: "○",
  },
  info: {
    chip: "bg-info-subtle text-info border-info/25",
    text: "text-info",
    accent: "border-l-info",
    glyph: "i",
  },
  success: {
    chip: "bg-success-subtle text-success border-success/25",
    text: "text-success",
    accent: "border-l-success",
    glyph: "✓",
  },
  warning: {
    chip: "bg-warning-subtle text-warning border-warning/25",
    text: "text-warning",
    accent: "border-l-warning",
    glyph: "!",
  },
  critical: {
    chip: "bg-critical-subtle text-critical border-critical/25",
    text: "text-critical",
    accent: "border-l-critical",
    glyph: "✕",
  },
  synthetic: {
    chip: "bg-synthetic-subtle text-synthetic border-synthetic/25",
    text: "text-synthetic",
    accent: "border-l-synthetic",
    glyph: "◆",
  },
  action: {
    chip: "bg-action-subtle text-action border-action/25",
    text: "text-action",
    accent: "border-l-action",
    glyph: "▸",
  },
};

/** How a capability state reads to an operator, and what it means for them. */
export const CAPABILITY_TONE: Record<string, { tone: Tone; label: string; meaning: string }> = {
  AVAILABLE: {
    tone: "success",
    label: "Available",
    meaning: "Connected and working now.",
  },
  DEGRADED: {
    tone: "warning",
    label: "Degraded",
    meaning: "Partially working. The shortfall is named.",
  },
  NOT_CONFIGURED: {
    tone: "neutral",
    label: "Not configured",
    meaning: "An adapter is missing. The remedy is installation work.",
  },
  BLOCKED_BY_POLICY: {
    tone: "critical",
    label: "Blocked by policy",
    meaning: "A rule refused this. There is a reason code and an owner.",
  },
  NEEDS_HUMAN: {
    tone: "info",
    label: "Needs a human",
    meaning: "The machine part is done. A person has not acted.",
  },
  QUARANTINED: {
    tone: "critical",
    label: "Quarantined",
    meaning: "Held pending review. Nothing downstream may use it.",
  },
  UNSUPPORTED: {
    tone: "neutral",
    label: "Does not exist",
    meaning: "This capability is not built and no switch enables it.",
  },
};

/** Readiness checklist item states. Unresolved is a block, not a blank. */
export const CHECKLIST_TONE: Record<string, { tone: Tone; label: string }> = {
  SATISFIED: { tone: "success", label: "Satisfied" },
  UNRESOLVED: { tone: "warning", label: "Unresolved" },
  BLOCKED: { tone: "critical", label: "Blocked" },
  NOT_APPLICABLE: { tone: "neutral", label: "Not applicable" },
};

export const SETUP_STEP_TONE: Record<string, { tone: Tone; label: string }> = {
  COMPLETE: { tone: "success", label: "Complete" },
  IN_PROGRESS: { tone: "info", label: "In progress" },
  NOT_STARTED: { tone: "neutral", label: "Not started" },
  BLOCKED: { tone: "critical", label: "Blocked" },
  NOT_APPLICABLE: { tone: "neutral", label: "Not applicable" },
};

/** Source operational status, derived from the gate rather than an enabled flag. */
export const SOURCE_STATUS_TONE: Record<string, { tone: Tone; label: string }> = {
  APPROVED: { tone: "success", label: "Approved" },
  BLOCKED: { tone: "critical", label: "Blocked" },
  DISABLED: { tone: "neutral", label: "Disabled" },
  UNRESOLVED: { tone: "warning", label: "Unresolved identity" },
  PROHIBITED: { tone: "critical", label: "Prohibited" },
};

export const CONNECTOR_TONE: Record<string, { tone: Tone; label: string }> = {
  HEALTHY: { tone: "success", label: "Healthy" },
  DEGRADED: { tone: "warning", label: "Degraded" },
  CONFIGURED_UNTESTED: { tone: "info", label: "Configured, untested" },
  NOT_CONFIGURED: { tone: "neutral", label: "Not configured" },
  BLOCKED: { tone: "critical", label: "Blocked" },
};

/**
 * Fact classification. A hypothesis must never look like a fact, so these are
 * given deliberately different weights rather than different hues of the same one.
 */
export const FACT_KIND_TONE: Record<string, { tone: Tone; label: string; hint: string }> = {
  FACT: { tone: "success", label: "Fact", hint: "Asserted by a source with recorded provenance." },
  ESTIMATE: {
    tone: "info",
    label: "Estimate",
    hint: "Computed from evidence. Carries a range and a confidence.",
  },
  HYPOTHESIS: {
    tone: "warning",
    label: "Hypothesis",
    hint: "A possibility, not evidence. Never an input to a calculation.",
  },
  UNKNOWN: {
    tone: "neutral",
    label: "Unknown",
    hint: "Not established. Unknown is never treated as favourable.",
  },
};

/** Reason-code severity, from the family the code belongs to. */
export const SEVERITY_TONE: Record<string, { tone: Tone; label: string }> = {
  HARD: { tone: "critical", label: "Hard block" },
  SOFT: { tone: "warning", label: "Conditional" },
  HUMAN: { tone: "info", label: "Human decision" },
};

/** Deal statuses that are terminal or otherwise off the forward path. */
const TERMINAL_CRITICAL = new Set([
  "BLOCKED",
  "REJECTED",
  "DO_NOT_CONTACT",
  "NO_AUTHORITY",
  "TITLE_FAILED",
  "BUYER_FAILED",
  "FUNDING_FAILED",
  "QUARANTINED",
  "MARKET_SUSPENDED",
]);

const TERMINAL_WARNING = new Set([
  "COMPLIANCE_HOLD",
  "LEGAL_REVIEW",
  "SOURCE_HOLD",
  "WITHDRAWN",
  "CANCELLED",
]);

export function dealStatusTone(status: string): Tone {
  if (TERMINAL_CRITICAL.has(status)) return "critical";
  if (TERMINAL_WARNING.has(status)) return "warning";
  if (status === "CLOSED") return "success";
  return "info";
}

export function toneFor(map: Record<string, { tone: Tone }>, key: string, fallback: Tone = "neutral"): Tone {
  return map[key]?.tone ?? fallback;
}

export function labelFor(map: Record<string, { label: string }>, key: string): string {
  return map[key]?.label ?? humanise(key);
}

// --- Resolvers --------------------------------------------------------------
//
// An unrecognised key resolves to a neutral entry that says so, rather than to
// a confident-looking default. A status the UI does not recognise is itself
// information: it usually means the server knows something this build does not.

export interface ToneEntry {
  tone: Tone;
  label: string;
}

function unknownEntry(key: string): ToneEntry {
  return { tone: "neutral", label: humanise(key) };
}

export function capabilityTone(state: string): { tone: Tone; label: string; meaning: string } {
  return (
    CAPABILITY_TONE[state] ?? {
      ...unknownEntry(state),
      meaning: "This state is not one the interface recognises.",
    }
  );
}

export function checklistTone(state: string): ToneEntry {
  return CHECKLIST_TONE[state] ?? unknownEntry(state);
}

export function setupStepTone(state: string): ToneEntry {
  return SETUP_STEP_TONE[state] ?? unknownEntry(state);
}

export function sourceStatusTone(state: string): ToneEntry {
  return SOURCE_STATUS_TONE[state] ?? unknownEntry(state);
}

export function connectorTone(state: string): ToneEntry {
  return CONNECTOR_TONE[state] ?? unknownEntry(state);
}

export function factKindTone(kind: string): { tone: Tone; label: string; hint: string } {
  return (
    FACT_KIND_TONE[kind] ?? {
      ...unknownEntry(kind),
      hint: "Not a recognised fact classification. Treat it as unestablished.",
    }
  );
}

export function severityTone(severity: string): ToneEntry {
  return SEVERITY_TONE[severity] ?? unknownEntry(severity);
}

export function toneStyle(tone: Tone) {
  return TONE_STYLES[tone];
}

/** Turns a canonical SCREAMING_SNAKE identifier into readable prose. */
export function humanise(value: string): string {
  return value
    .replace(/[_.]/g, " ")
    .toLowerCase()
    .replace(/^./, (c) => c.toUpperCase());
}
