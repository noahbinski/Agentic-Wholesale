/**
 * Display primitives shared by every surface.
 *
 * All server components: none of them holds state, and shipping JavaScript for a
 * badge would be a waste of an operator's first paint.
 */
import type { ReactNode } from "react";

import { TONE_STYLES, type Tone } from "./status";

export function cx(...parts: Array<string | false | null | undefined>): string {
  return parts.filter(Boolean).join(" ");
}

// --- StatusBadge ------------------------------------------------------------

export interface StatusBadgeProps {
  tone: Tone;
  label: string;
  /** Optional longer form announced to assistive technology. */
  description?: string;
  size?: "sm" | "md";
  className?: string;
}

/**
 * A status, conveyed by colour *and* glyph *and* text.
 *
 * The glyph is `aria-hidden` because the label already carries the meaning; the
 * point of the glyph is that the badge survives greyscale printing and colour
 * vision deficiency, not that it adds information.
 */
export function StatusBadge({ tone, label, description, size = "md", className }: StatusBadgeProps) {
  const style = TONE_STYLES[tone];
  return (
    <span
      className={cx(
        "inline-flex items-center gap-1.5 rounded-sm border font-medium whitespace-nowrap",
        size === "sm" ? "px-1.5 py-0.5 text-meta" : "px-2 py-0.5 text-meta",
        style.chip,
        className,
      )}
      title={description}
    >
      <span aria-hidden="true" className="leading-none opacity-70">
        {style.glyph}
      </span>
      <span>{label}</span>
      {description ? <span className="wos-sr-only">. {description}</span> : null}
    </span>
  );
}

// --- HashDisplay ------------------------------------------------------------

export interface HashDisplayProps {
  value: string | null | undefined;
  label?: string;
  /** Characters shown before eliding. The full value stays in the title and DOM. */
  length?: number;
  className?: string;
}

/**
 * A content hash, shortened for scanning but never truncated in the DOM.
 *
 * The full value is present so an operator can select and copy it, and so an
 * approval that binds to a hash can be verified against what was displayed.
 */
export function HashDisplay({ value, label, length = 12, className }: HashDisplayProps) {
  if (!value) {
    return (
      <span className={cx("wos-mono text-ink-tertiary", className)} title="No hash recorded">
        —
      </span>
    );
  }
  const short = value.length > length ? `${value.slice(0, length)}…` : value;
  return (
    <span className={cx("inline-flex items-baseline gap-1.5", className)}>
      {label ? <span className="text-meta text-ink-secondary">{label}</span> : null}
      <code className="wos-mono rounded-sm bg-surface-sunken px-1.5 py-0.5 text-ink-secondary" title={value}>
        {short}
      </code>
      <span className="wos-sr-only">Full value: {value}</span>
    </span>
  );
}

// --- VersionPill ------------------------------------------------------------

export interface VersionPillProps {
  path: string;
  version?: string | null;
  hash?: string | null;
  status?: string | null;
  /** Renders distinctly when the version is expiring or mismatched. */
  attention?: boolean;
  className?: string;
}

export function VersionPill({ path, version, hash, status, attention, className }: VersionPillProps) {
  return (
    <span
      className={cx(
        "inline-flex flex-wrap items-baseline gap-x-2 gap-y-0.5 rounded-sm border px-2 py-1",
        attention ? "border-warning/40 bg-warning-subtle" : "border-line bg-surface-sunken",
        className,
      )}
    >
      <code className="wos-mono text-ink-secondary">{path}</code>
      <span className="text-meta font-medium text-ink">v{version ?? "unversioned"}</span>
      {status ? <span className="text-meta text-ink-secondary">{status}</span> : null}
      {hash ? <HashDisplay value={hash} length={10} /> : null}
    </span>
  );
}

// --- FactKindBadge ----------------------------------------------------------

import { factKindTone } from "./status";

export function FactKindBadge({ kind, className }: { kind: string; className?: string }) {
  const entry = factKindTone(kind);
  return (
    <StatusBadge
      tone={entry.tone}
      label={entry.label}
      description={entry.hint}
      size="sm"
      className={cx(kind === "HYPOTHESIS" && "italic", className)}
    />
  );
}

// --- RangeValue -------------------------------------------------------------

export interface RangeValueProps {
  low?: string | number | null;
  base?: string | number | null;
  high?: string | number | null;
  unit?: string;
  confidence?: string | null;
  basis?: string | null;
  /** Rendered instead of the range when the value is not established. */
  unknownReason?: string | null;
  className?: string;
}

/**
 * A range, never collapsed to one bold number.
 *
 * The base is emphasised because it is what an operator reads first, but the low
 * and high sit beside it at the same size. Presenting only the base would turn a
 * range into a false precision.
 */
export function RangeValue({
  low,
  base,
  high,
  unit = "",
  confidence,
  basis,
  unknownReason,
  className,
}: RangeValueProps) {
  if (unknownReason) {
    return (
      <div className={cx("flex flex-col gap-0.5", className)}>
        <div className="flex items-center gap-2">
          <FactKindBadge kind="UNKNOWN" />
          <span className="text-ink-tertiary">Not established</span>
        </div>
        <p className="text-meta text-ink-secondary">{unknownReason}</p>
      </div>
    );
  }
  return (
    <div className={cx("flex flex-col gap-0.5", className)}>
      <div className="flex items-baseline gap-1.5 wos-mono text-body">
        <span className="text-ink-secondary">{format(low, unit)}</span>
        <span aria-hidden="true" className="text-ink-tertiary">
          ·
        </span>
        <span className="font-semibold text-ink">{format(base, unit)}</span>
        <span aria-hidden="true" className="text-ink-tertiary">
          ·
        </span>
        <span className="text-ink-secondary">{format(high, unit)}</span>
      </div>
      <p className="text-meta text-ink-secondary">
        <span className="wos-sr-only">Low {format(low, unit)}, base {format(base, unit)}, high {format(high, unit)}. </span>
        {confidence ? <>Confidence {confidence.toLowerCase()}</> : null}
        {confidence && basis ? " · " : null}
        {basis}
      </p>
    </div>
  );
}

function format(value: string | number | null | undefined, unit: string): string {
  if (value === null || value === undefined || value === "") return "—";
  const numeric = typeof value === "number" ? value : Number(value);
  if (Number.isNaN(numeric)) return String(value);
  const rendered = numeric.toLocaleString("en-US", { maximumFractionDigits: 0 });
  return unit === "USD" ? `$${rendered}` : `${rendered}${unit ? ` ${unit}` : ""}`;
}

// --- EmptyState -------------------------------------------------------------

export interface EmptyStateProps {
  title: string;
  body: ReactNode;
  tone?: Tone;
  /** What the operator can do next. Omit rather than inventing one. */
  action?: ReactNode;
  className?: string;
}

export function EmptyState({ title, body, tone = "neutral", action, className }: EmptyStateProps) {
  const style = TONE_STYLES[tone];
  return (
    <div className={cx("wos-panel border-l-2 p-6", style.accent, className)}>
      <h3 className="text-section font-semibold text-ink">{title}</h3>
      <div className="mt-2 max-w-prose text-ink-secondary">{body}</div>
      {action ? <div className="mt-4">{action}</div> : null}
    </div>
  );
}

// --- Panel and section ------------------------------------------------------

export function Panel({
  title,
  description,
  actions,
  children,
  tone,
  className,
}: {
  title?: ReactNode;
  description?: ReactNode;
  actions?: ReactNode;
  children: ReactNode;
  tone?: Tone;
  className?: string;
}) {
  return (
    <section className={cx("wos-panel", tone && `border-l-2 ${TONE_STYLES[tone].accent}`, className)}>
      {(title || actions) && (
        <header className="flex flex-wrap items-start justify-between gap-3 border-b border-line px-4 py-3">
          <div>
            {title ? <h2 className="text-section font-semibold text-ink">{title}</h2> : null}
            {description ? <p className="mt-0.5 text-meta text-ink-secondary">{description}</p> : null}
          </div>
          {actions ? <div className="flex items-center gap-2">{actions}</div> : null}
        </header>
      )}
      <div className="px-4 py-3">{children}</div>
    </section>
  );
}

export function DefinitionRow({
  term,
  children,
  mono,
}: {
  term: string;
  children: ReactNode;
  mono?: boolean;
}) {
  return (
    <div className="grid grid-cols-1 gap-0.5 border-b border-line py-2 last:border-b-0 sm:grid-cols-[minmax(11rem,18rem)_1fr] sm:gap-4">
      <dt className="text-meta font-medium text-ink-secondary">{term}</dt>
      <dd className={cx("text-body text-ink", mono && "wos-mono")}>{children}</dd>
    </div>
  );
}

/**
 * A horizontally scrollable container that a keyboard can reach.
 *
 * A scroll region with no focusable child is unreachable without a mouse, which
 * on a wide operational table means the right-hand columns simply do not exist
 * for a keyboard user. `tabIndex={0}` makes the region itself focusable and
 * arrow-scrollable; the label tells a screen-reader user what they landed on.
 */
export function ScrollableRegion({
  label,
  children,
  className,
}: {
  label: string;
  children: ReactNode;
  className?: string;
}) {
  return (
    <div
      role="region"
      aria-label={label}
      tabIndex={0}
      className={cx("overflow-x-auto", className)}
    >
      {children}
    </div>
  );
}

/** A value that is unknown because a dependency is missing - never rendered as zero. */
export function UnknownValue({ reason }: { reason: string }) {
  return (
    <span className="inline-flex items-center gap-1.5 text-ink-tertiary" title={reason}>
      <span aria-hidden="true">—</span>
      <span className="text-meta">unknown</span>
      <span className="wos-sr-only">Unknown. {reason}</span>
    </span>
  );
}
