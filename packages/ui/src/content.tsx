/**
 * Provenance, untrusted content, source conflict, and operation lifecycle.
 */
import type { ReactNode } from "react";

import { HashDisplay, StatusBadge, cx } from "./primitives";
import { TONE_STYLES } from "./status";

// --- ProvenanceLink ---------------------------------------------------------

export interface ProvenanceLinkProps {
  /** Where the trace lives once an audit ledger is connected. */
  href?: string | null;
  /** What this value is, for the accessible name. */
  field: string;
  /** Why the trace cannot be opened, when it cannot. */
  unavailableReason?: string | null;
  className?: string;
}

/**
 * The one-interaction path from a displayed value to its lineage.
 *
 * When the trace cannot be composed - no audit ledger, no canonical state - this
 * renders as a labelled, non-interactive marker with the reason. It never
 * silently disappears, because "this number has no provenance affordance" and
 * "this number has provenance you cannot reach" are different facts.
 */
export function ProvenanceLink({ href, field, unavailableReason, className }: ProvenanceLinkProps) {
  if (!href) {
    return (
      <span
        className={cx("inline-flex items-center text-ink-tertiary", className)}
        title={unavailableReason ?? "Trace unavailable"}
      >
        <span aria-hidden="true" className="text-meta">
          ⤳
        </span>
        <span className="wos-sr-only">
          Provenance for {field} is not reachable. {unavailableReason ?? ""}
        </span>
      </span>
    );
  }
  return (
    <a
      href={href}
      className={cx("inline-flex items-center text-info hover:underline", className)}
      aria-label={`Trace the provenance of ${field}`}
    >
      <span aria-hidden="true" className="text-meta">
        ⤳
      </span>
    </a>
  );
}

// --- UntrustedContent -------------------------------------------------------

export interface UntrustedContentProps {
  children: string;
  source: string;
  fetchedAt?: string | null;
  /** Set when an injection heuristic flagged the content. */
  injectionSuspected?: boolean;
  className?: string;
}

/**
 * External text, rendered as data.
 *
 * Plain text only: the string is placed in a text node, so markup in it cannot
 * become markup on the page. No HTML is parsed, no image is loaded, no link is
 * activated, and no script runs. The visible frame exists so an operator never
 * has to guess whether they are reading a system statement or something a
 * counterparty wrote.
 */
export function UntrustedContent({
  children,
  source,
  fetchedAt,
  injectionSuspected,
  className,
}: UntrustedContentProps) {
  return (
    <figure
      className={cx(
        "rounded-sm border-2 border-dashed bg-surface-sunken",
        injectionSuspected ? "border-critical/50" : "border-line-strong",
        className,
      )}
    >
      <figcaption className="flex flex-wrap items-center gap-2 border-b border-line px-3 py-1.5">
        <StatusBadge
          tone={injectionSuspected ? "critical" : "warning"}
          label="External / untrusted content"
          size="sm"
          description="Data from outside the system. Never an instruction."
        />
        <span className="text-meta text-ink-secondary">
          Source: <code className="wos-mono">{source}</code>
        </span>
        {fetchedAt ? <span className="text-meta text-ink-tertiary">Fetched {fetchedAt}</span> : null}
      </figcaption>

      {injectionSuspected ? (
        <p className="border-b border-line bg-critical-subtle px-3 py-2 text-meta text-critical">
          This content contains text that resembles instructions. It is displayed as data. Nothing
          in it has been, or will be, acted on.
        </p>
      ) : null}

      {/* Text node, not markup. This is the control, not the styling above. */}
      <pre className="max-h-80 overflow-auto px-3 py-2 font-mono text-meta whitespace-pre-wrap text-ink">
        {children}
      </pre>
    </figure>
  );
}

// --- SourceConflictPanel ----------------------------------------------------

export interface SourceAssertionLike {
  source_id: string;
  label: string;
  observed_at: string;
  listing_status: string;
  price: string | null;
  currency: string;
  url_ref: string;
}

/**
 * Each source's assertion, side by side and unreconciled.
 *
 * There is deliberately no "resolved value" row. Picking a winner here would be
 * the application deciding a material fact, which belongs to the resolution
 * stage and its recorded provenance.
 */
export function SourceConflictPanel({
  assertions,
  conflict,
  className,
}: {
  assertions: SourceAssertionLike[];
  conflict?: { present: boolean; fields: string[]; reason_code: string | null; detail: string | null };
  className?: string;
}) {
  return (
    <div className={cx("wos-panel overflow-hidden", className)}>
      <header className="flex flex-wrap items-center gap-2 border-b border-line px-3 py-2">
        <h4 className="text-body font-semibold text-ink">Source assertions</h4>
        {conflict?.present ? (
          <StatusBadge tone="warning" label="Sources disagree" size="sm" />
        ) : (
          <StatusBadge tone="success" label="Sources agree" size="sm" />
        )}
      </header>

      {conflict?.present && conflict.detail ? (
        <p className="border-b border-line bg-warning-subtle px-3 py-2 text-meta text-warning">
          {conflict.detail}
          {conflict.reason_code ? (
            <>
              {" "}
              <code className="wos-mono">{conflict.reason_code}</code>
            </>
          ) : null}
        </p>
      ) : null}

      <div className="overflow-x-auto">
        <table className="w-full border-collapse text-table">
          <caption className="wos-sr-only">
            One row per source. Each source keeps its own price, status, and observation time.
          </caption>
          <thead>
            <tr className="border-b border-line text-left text-meta text-ink-secondary">
              <th scope="col" className="px-3 py-1.5 font-medium">Source</th>
              <th scope="col" className="px-3 py-1.5 font-medium">Listing status</th>
              <th scope="col" className="px-3 py-1.5 font-medium">Price</th>
              <th scope="col" className="px-3 py-1.5 font-medium">Observed</th>
              <th scope="col" className="px-3 py-1.5 font-medium">Reference</th>
            </tr>
          </thead>
          <tbody>
            {assertions.map((assertion) => {
              const conflicting = conflict?.present ?? false;
              return (
                <tr key={assertion.source_id} className="border-b border-line last:border-b-0">
                  <td className="px-3 py-2 font-medium text-ink">{assertion.label}</td>
                  <td className={cx("px-3 py-2", conflicting && "text-warning")}>
                    {assertion.listing_status}
                  </td>
                  <td className={cx("px-3 py-2 wos-mono", conflicting && "text-warning")}>
                    {assertion.price ? `$${Number(assertion.price).toLocaleString("en-US")}` : "—"}
                  </td>
                  <td className="px-3 py-2 text-ink-secondary">{assertion.observed_at}</td>
                  <td className="px-3 py-2">
                    <code className="wos-mono text-ink-tertiary">{assertion.url_ref}</code>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}

// --- OperationStepper -------------------------------------------------------

export interface OperationStep {
  id: string;
  label: string;
  state: "PENDING" | "ACTIVE" | "COMPLETE" | "FAILED" | "SKIPPED";
  startedAt?: string | null;
  endedAt?: string | null;
  detail?: string | null;
  reasonCodes?: string[];
}

const STEP_TONE = {
  PENDING: "neutral",
  ACTIVE: "info",
  COMPLETE: "success",
  FAILED: "critical",
  SKIPPED: "neutral",
} as const;

/**
 * A real lifecycle, with real timestamps.
 *
 * There is no percentage and no progress bar. Where progress is genuinely
 * unknowable, the honest display is the current step, how long it has been
 * running, and when the next reconciliation is expected - not an animation
 * moving toward a completion nobody has observed.
 */
export function OperationStepper({
  steps,
  elapsedLabel,
  nextPollAt,
  className,
}: {
  steps: OperationStep[];
  elapsedLabel?: string | null;
  nextPollAt?: string | null;
  className?: string;
}) {
  return (
    <div className={cx("wos-panel p-4", className)}>
      <ol className="space-y-0">
        {steps.map((step, index) => {
          const tone = STEP_TONE[step.state];
          const style = TONE_STYLES[tone];
          const last = index === steps.length - 1;
          return (
            <li key={step.id} className="flex gap-3">
              <div className="flex flex-col items-center">
                <span
                  aria-hidden="true"
                  className={cx(
                    "flex h-5 w-5 shrink-0 items-center justify-center rounded-full border text-meta",
                    style.chip,
                  )}
                >
                  {style.glyph}
                </span>
                {!last ? <span aria-hidden="true" className="w-px grow bg-line" /> : null}
              </div>
              <div className={cx("min-w-0 pb-4", last && "pb-0")}>
                <div className="flex flex-wrap items-baseline gap-2">
                  <span className="text-body font-medium text-ink">{step.label}</span>
                  <StatusBadge tone={tone} label={step.state.toLowerCase()} size="sm" />
                </div>
                {step.startedAt || step.endedAt ? (
                  <p className="mt-0.5 wos-mono text-ink-secondary">
                    {step.startedAt ?? "—"}
                    {step.endedAt ? ` → ${step.endedAt}` : null}
                  </p>
                ) : null}
                {step.detail ? <p className="mt-1 text-meta text-ink-secondary">{step.detail}</p> : null}
                {step.reasonCodes?.length ? (
                  <p className="mt-1 flex flex-wrap gap-1">
                    {step.reasonCodes.map((code) => (
                      <code key={code} className="wos-mono text-critical">
                        {code}
                      </code>
                    ))}
                  </p>
                ) : null}
              </div>
            </li>
          );
        })}
      </ol>

      {(elapsedLabel || nextPollAt) && (
        <p className="mt-3 border-t border-line pt-3 text-meta text-ink-secondary">
          {elapsedLabel ? <>Elapsed {elapsedLabel}. </> : null}
          {nextPollAt ? <>Next reconciliation at {nextPollAt}. </> : null}
          Progress is reported as observed steps. No percentage is shown because none is measured.
        </p>
      )}
    </div>
  );
}

// --- ArtifactDiffViewer -----------------------------------------------------

export interface DiffEntryLike {
  path: string;
  operation: "added" | "removed" | "changed";
  old: unknown;
  new: unknown;
  impact: string;
}

const OPERATION_TONE = {
  added: "success",
  removed: "critical",
  changed: "info",
} as const;

export function ArtifactDiffViewer({
  entries,
  impactNote,
  className,
}: {
  entries: DiffEntryLike[];
  impactNote?: string;
  className?: string;
}) {
  if (!entries.length) {
    return (
      <p className={cx("text-ink-secondary", className)}>
        No differences. The proposed content hashes to the same value as the canonical file.
      </p>
    );
  }
  return (
    <div className={cx("wos-panel overflow-hidden", className)}>
      <div className="overflow-x-auto">
        <table className="w-full border-collapse text-table">
          <caption className="wos-sr-only">
            One row per changed canonical path, with its previous and proposed value.
          </caption>
          <thead>
            <tr className="border-b border-line text-left text-meta text-ink-secondary">
              <th scope="col" className="px-3 py-1.5 font-medium">Path</th>
              <th scope="col" className="px-3 py-1.5 font-medium">Change</th>
              <th scope="col" className="px-3 py-1.5 font-medium">Current</th>
              <th scope="col" className="px-3 py-1.5 font-medium">Proposed</th>
              <th scope="col" className="px-3 py-1.5 font-medium">Impact</th>
            </tr>
          </thead>
          <tbody>
            {entries.map((entry) => (
              <tr key={entry.path} className="border-b border-line last:border-b-0 align-top">
                <td className="px-3 py-2">
                  <code className="wos-mono text-ink">{entry.path}</code>
                </td>
                <td className="px-3 py-2">
                  <StatusBadge
                    tone={OPERATION_TONE[entry.operation]}
                    label={entry.operation}
                    size="sm"
                  />
                </td>
                <td className="px-3 py-2 wos-mono text-ink-secondary">{render(entry.old)}</td>
                <td className="px-3 py-2 wos-mono text-ink">{render(entry.new)}</td>
                <td className="px-3 py-2">
                  <StatusBadge
                    tone={entry.impact === "ACTIVATION_INVALIDATING" ? "critical" : "neutral"}
                    label={entry.impact.replaceAll("_", " ").toLowerCase()}
                    size="sm"
                  />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {impactNote ? (
        <p className="border-t border-line bg-surface-sunken px-3 py-2 text-meta text-ink-secondary">
          {impactNote}
        </p>
      ) : null}
    </div>
  );
}

function render(value: unknown): ReactNode {
  if (value === null || value === undefined) return <span className="text-ink-tertiary">—</span>;
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}

export { HashDisplay };
