/**
 * Capability, reason, and gate components.
 *
 * These carry most of the honesty burden in the interface. The distinctions they
 * preserve - missing adapter versus policy block versus unsupported - are the
 * difference between an operator installing something, escalating something, or
 * stopping.
 */
import type { ReactNode } from "react";

import { StatusBadge, cx } from "./primitives";
import {
  SEVERITY_TONE,
  TONE_STYLES,
  type Tone,
  capabilityTone,
  humanise,
  severityTone,
} from "./status";

// --- CapabilityBanner -------------------------------------------------------

export interface CapabilityLike {
  capability: string;
  state: string;
  reason: string;
  required_adapter?: string | null;
  operational_consequence?: string;
  remediation?: {
    summary: string;
    steps: string[];
    setup_route: string | null;
    documentation: string | null;
  } | null;
  depends_on?: string[];
}

/**
 * States a capability's absence, its consequence, and the way to resolve it.
 *
 * Deliberately never says "unavailable" without saying *why* and *what that
 * costs you*. A banner that only says something is off teaches operators to
 * ignore banners.
 */
export function CapabilityBanner({
  capability,
  compact,
  className,
}: {
  capability: CapabilityLike;
  compact?: boolean;
  className?: string;
}) {
  const entry = capabilityTone(capability.state);
  const style = TONE_STYLES[entry.tone];

  return (
    <div
      className={cx("wos-panel border-l-2 p-4", style.accent, className)}
      role={entry.tone === "critical" ? "alert" : "status"}
    >
      <div className="flex flex-wrap items-center gap-2">
        <StatusBadge tone={entry.tone} label={entry.label} />
        <h3 className="text-body font-semibold text-ink">
          {humanise(capability.capability)}
        </h3>
      </div>

      <p className="mt-2 max-w-prose text-ink-secondary">{capability.reason}</p>

      {!compact && capability.operational_consequence ? (
        <p className="mt-2 max-w-prose text-ink">
          <span className="font-medium">What this means: </span>
          {capability.operational_consequence}
        </p>
      ) : null}

      {!compact && capability.required_adapter ? (
        <p className="mt-2 text-meta text-ink-secondary">
          Required adapter: <code className="wos-mono">{capability.required_adapter}</code>
        </p>
      ) : null}

      {!compact && capability.depends_on?.length ? (
        <p className="mt-1 text-meta text-ink-secondary">
          Depends on {capability.depends_on.map(humanise).join(", ")}.
        </p>
      ) : null}

      {!compact && capability.remediation ? (
        <div className="mt-3 border-t border-line pt-3">
          <p className="text-body font-medium text-ink">{capability.remediation.summary}</p>
          {capability.remediation.steps.length ? (
            <ol className="mt-2 list-decimal space-y-1 pl-5 text-meta text-ink-secondary">
              {capability.remediation.steps.map((step) => (
                <li key={step}>{step}</li>
              ))}
            </ol>
          ) : null}
          <div className="mt-2 flex flex-wrap gap-3 text-meta">
            {capability.remediation.setup_route ? (
              <a className="font-medium text-info underline" href={capability.remediation.setup_route}>
                Open setup
              </a>
            ) : null}
            {capability.remediation.documentation ? (
              <code className="wos-mono text-ink-secondary">
                {capability.remediation.documentation}
              </code>
            ) : null}
          </div>
        </div>
      ) : null}
    </div>
  );
}

// --- CapabilityGate ---------------------------------------------------------

/**
 * Renders children only when the capability is usable.
 *
 * Note what it does *not* do: render a disabled version of the control. A
 * disabled control implies an override exists behind a permission, which for an
 * unconnected adapter or a hard gate is untrue.
 */
export function CapabilityGate({
  capability,
  children,
  fallback,
}: {
  capability: CapabilityLike | undefined;
  children: ReactNode;
  fallback?: ReactNode;
}) {
  const usable = capability?.state === "AVAILABLE" || capability?.state === "DEGRADED";
  if (usable) return <>{children}</>;
  if (fallback !== undefined) return <>{fallback}</>;
  if (!capability) return null;
  return <CapabilityBanner capability={capability} compact />;
}

// --- ReasonCodeBadge --------------------------------------------------------

export interface ReasonCodeLike {
  code: string;
  family?: string;
  meaning?: string;
  severity?: string;
  references?: string[];
  source_path?: string;
}

export function ReasonCodeBadge({
  code,
  registry,
  className,
}: {
  code: string;
  registry?: Record<string, ReasonCodeLike>;
  className?: string;
}) {
  const entry = registry?.[code];
  const severity = entry?.severity ?? "SOFT";
  const tone = SEVERITY_TONE[severity]?.tone ?? "warning";
  return (
    <code
      className={cx(
        "wos-mono inline-flex items-center rounded-sm border px-1.5 py-0.5",
        TONE_STYLES[tone].chip,
        className,
      )}
      title={entry?.meaning ?? "This code is not defined in the taxonomy."}
    >
      {code}
    </code>
  );
}

/**
 * The full resolution of a reason code.
 *
 * When the taxonomy does not define a code, this says so rather than inventing a
 * meaning. A UI that explains a code the engine cannot emit is describing
 * behaviour the system does not have.
 */
export function ReasonCodeDetail({ code, entry }: { code: string; entry?: ReasonCodeLike }) {
  if (!entry) {
    return (
      <div className="wos-panel border-l-2 border-l-critical p-3">
        <code className="wos-mono text-critical">{code}</code>
        <p className="mt-1 text-meta text-ink-secondary">
          Not defined in the reason-code taxonomy. A stage emitting this code would fail
          validation. No explanation is offered because none can be derived.
        </p>
      </div>
    );
  }
  const severity = severityTone(entry.severity ?? "SOFT");
  return (
    <div className="wos-panel p-3">
      <div className="flex flex-wrap items-center gap-2">
        <code className="wos-mono font-medium text-ink">{entry.code}</code>
        {severity ? <StatusBadge tone={severity.tone} label={severity.label} size="sm" /> : null}
        <span className="text-meta text-ink-secondary">{entry.family}</span>
      </div>
      <p className="mt-2 text-ink">{entry.meaning}</p>
      {entry.references?.length ? (
        <ul className="mt-2 space-y-0.5">
          {entry.references.map((reference) => (
            <li key={reference} className="wos-mono text-ink-secondary">
              {reference}
            </li>
          ))}
        </ul>
      ) : null}
      {entry.source_path ? (
        <p className="mt-2 text-meta text-ink-tertiary">
          Defined in <code className="wos-mono">{entry.source_path}</code>
        </p>
      ) : null}
    </div>
  );
}

// --- ReasonPanel ------------------------------------------------------------

export interface ReasonPanelProps {
  title: string;
  passed: boolean;
  reasonCodes: string[];
  detail?: string[];
  registry?: Record<string, ReasonCodeLike>;
  /** Which policy or configuration produced this decision. */
  governingPath?: string | null;
  governingVersion?: string | null;
  ownerRole?: string | null;
  evaluatedAt?: string | null;
  /** Whether re-running is permitted, when that is knowable. */
  rerunPermitted?: boolean | null;
  unknownCodes?: string[];
  className?: string;
}

/**
 * The gate result, in full.
 *
 * Everything the surface contracts require is here: the primary code, the
 * contributing codes, the governing policy and version, the exact detail, the
 * owner, and when it was evaluated. There is no "Something went wrong" path.
 */
export function ReasonPanel({
  title,
  passed,
  reasonCodes,
  detail = [],
  registry,
  governingPath,
  governingVersion,
  ownerRole,
  evaluatedAt,
  rerunPermitted,
  unknownCodes = [],
  className,
}: ReasonPanelProps) {
  const tone: Tone = passed ? "success" : "critical";
  const primary = reasonCodes[0];
  const contributing = reasonCodes.slice(1);

  return (
    <section
      className={cx("wos-panel border-l-2 p-4", TONE_STYLES[tone].accent, className)}
      aria-labelledby="reason-panel-title"
    >
      <div className="flex flex-wrap items-center gap-2">
        <StatusBadge tone={tone} label={passed ? "Passed" : "Blocked"} />
        <h3 id="reason-panel-title" className="text-section font-semibold text-ink">
          {title}
        </h3>
      </div>

      {passed ? (
        <p className="mt-2 text-ink-secondary">Every checked condition is satisfied.</p>
      ) : (
        <>
          {primary ? (
            <div className="mt-3">
              <p className="text-meta font-medium tracking-wide text-ink-secondary uppercase">
                Primary reason
              </p>
              <div className="mt-1">
                <ReasonCodeDetail code={primary} entry={registry?.[primary]} />
              </div>
            </div>
          ) : null}

          {contributing.length ? (
            <div className="mt-3">
              <p className="text-meta font-medium tracking-wide text-ink-secondary uppercase">
                Contributing reasons
              </p>
              <ul className="mt-1 flex flex-wrap gap-1.5">
                {contributing.map((code, index) => (
                  <li key={`${code}-${index}`}>
                    <ReasonCodeBadge code={code} registry={registry} />
                  </li>
                ))}
              </ul>
            </div>
          ) : null}

          {detail.length ? (
            <div className="mt-3">
              <p className="text-meta font-medium tracking-wide text-ink-secondary uppercase">
                Exact detail
              </p>
              <ul className="mt-1 space-y-1 text-ink">
                {detail.map((line, index) => (
                  <li key={index} className="flex gap-2">
                    <span aria-hidden="true" className="text-ink-tertiary">
                      ·
                    </span>
                    <span>{line}</span>
                  </li>
                ))}
              </ul>
            </div>
          ) : null}

          {unknownCodes.length ? (
            <p className="mt-3 text-meta text-critical">
              {unknownCodes.length} reason code(s) are not defined in the taxonomy:{" "}
              <code className="wos-mono">{unknownCodes.join(", ")}</code>. This is a defect in the
              emitting stage, not a display problem.
            </p>
          ) : null}
        </>
      )}

      <dl className="mt-4 grid gap-x-6 gap-y-1 border-t border-line pt-3 text-meta sm:grid-cols-2">
        {governingPath ? (
          <Meta term="Governed by">
            <code className="wos-mono">{governingPath}</code>
            {governingVersion ? ` @${governingVersion}` : null}
          </Meta>
        ) : null}
        {ownerRole ? <Meta term="Owner">{ownerRole}</Meta> : null}
        {evaluatedAt ? <Meta term="Evaluated">{evaluatedAt}</Meta> : null}
        {rerunPermitted !== null && rerunPermitted !== undefined ? (
          <Meta term="Re-run">{rerunPermitted ? "Permitted" : "Not permitted"}</Meta>
        ) : null}
      </dl>
    </section>
  );
}

function Meta({ term, children }: { term: string; children: ReactNode }) {
  return (
    <div className="flex gap-2">
      <dt className="shrink-0 text-ink-secondary">{term}</dt>
      <dd className="text-ink">{children}</dd>
    </div>
  );
}

// --- Class E notice ---------------------------------------------------------

/**
 * States that a capability does not exist, without offering a control for it.
 *
 * The wording matters: "does not exist" rather than "unavailable", because
 * "unavailable" invites an operator to look for the thing that would make it
 * available.
 */
export function DoesNotExistNotice({
  what,
  why,
  className,
}: {
  what: string;
  why: string;
  className?: string;
}) {
  return (
    <div className={cx("rounded-sm border border-line bg-surface-sunken p-3", className)}>
      <p className="text-body font-medium text-ink">{what} does not exist in this system.</p>
      <p className="mt-1 max-w-prose text-meta text-ink-secondary">{why}</p>
    </div>
  );
}
