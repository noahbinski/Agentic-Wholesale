import { CapabilityBanner, EmptyState, StatusBadge } from "@wholesale-os/ui";

import type { Failed } from "@/lib/api";

/**
 * Renders a refusal in the vocabulary the API used.
 *
 * The four cases below lead an operator to four different actions, so they get
 * four different treatments. Collapsing them into one "unavailable" card is the
 * failure this component exists to prevent.
 */
export function UnavailableSurface({
  surface,
  result,
  whatYouWouldSee,
}: {
  surface: string;
  result: Failed;
  /** What this screen shows once the dependency is connected. */
  whatYouWouldSee: string;
}) {
  if (result.unreachable) {
    return (
      <EmptyState
        tone="critical"
        title="The application API is not reachable"
        body={
          <>
            <p>{result.message}</p>
            <p className="mt-2 text-meta">
              This is a connectivity failure, not a policy decision. Nothing about your
              configuration has changed.
            </p>
          </>
        }
      />
    );
  }

  const problem = result.problem;

  if (problem?.isCapabilityUnavailable) {
    return (
      <div className="space-y-4">
        <CapabilityBanner
          capability={{
            capability: problem.body.required_capability ?? "UNKNOWN",
            state: problem.body.capability_state ?? "NOT_CONFIGURED",
            reason: problem.body.detail,
            operational_consequence: whatYouWouldSee,
            remediation: problem.body.resolution.length
              ? {
                  summary: problem.body.resolution[0]?.detail ?? "Connect the required adapter.",
                  steps: problem.body.resolution[0]?.required_evidence ?? [],
                  setup_route: "/setup/integrations",
                  documentation: problem.body.resolution[0]?.runbook ?? null,
                }
              : null,
          }}
        />
        <p className="max-w-prose text-meta text-ink-secondary">
          {surface} is not showing an empty list. It is showing that the record store it reads
          from is not connected — a different fact, and one with a different remedy.
        </p>
      </div>
    );
  }

  if (problem?.isUnsupported) {
    return (
      <EmptyState
        tone="neutral"
        title={`${surface} does not exist in this build`}
        body={
          <>
            <p>{problem.body.detail}</p>
            <p className="mt-2 text-meta">
              No control is rendered for it. A disabled button here would imply an override
              exists.
            </p>
          </>
        }
      />
    );
  }

  if (problem?.isPolicyBlock) {
    return (
      <div className="space-y-3">
        <EmptyState
          tone="critical"
          title={problem.body.title}
          body={
            <>
              <p>{problem.body.detail}</p>
              {problem.reasonCodes.length ? (
                <ul className="mt-3 flex flex-wrap gap-1.5">
                  {problem.reasonCodes.map((code) => (
                    <li key={code}>
                      <code className="wos-mono rounded-sm border border-critical/25 bg-critical-subtle px-1.5 py-0.5 text-critical">
                        {code}
                      </code>
                    </li>
                  ))}
                </ul>
              ) : null}
              {problem.body.resolution.map((resolution, index) => (
                <div key={index} className="mt-3 border-t border-line pt-3">
                  <p className="text-body font-medium text-ink">
                    {resolution.detail ?? "Required to resolve"}
                  </p>
                  {resolution.owner_role ? (
                    <p className="mt-1 text-meta text-ink-secondary">
                      Owner: {resolution.owner_role}
                    </p>
                  ) : null}
                  {resolution.required_evidence?.length ? (
                    <ul className="mt-1 list-disc space-y-0.5 pl-5 text-meta text-ink-secondary">
                      {resolution.required_evidence.map((item) => (
                        <li key={item}>{item}</li>
                      ))}
                    </ul>
                  ) : null}
                  {resolution.runbook ? (
                    <p className="mt-1 wos-mono text-ink-tertiary">{resolution.runbook}</p>
                  ) : null}
                </div>
              ))}
            </>
          }
        />
      </div>
    );
  }

  return (
    <EmptyState
      tone="warning"
      title={problem?.body.title ?? "This view could not load"}
      body={
        <>
          <p>{result.message}</p>
          {problem?.body.request_id ? (
            <p className="mt-2 wos-mono text-meta text-ink-tertiary">
              Request {problem.body.request_id}
            </p>
          ) : null}
        </>
      }
    />
  );
}

/** Page heading with an optional status and description. */
export function PageHeader({
  title,
  description,
  badge,
  actions,
}: {
  title: string;
  description?: React.ReactNode;
  badge?: { tone: Parameters<typeof StatusBadge>[0]["tone"]; label: string };
  actions?: React.ReactNode;
}) {
  return (
    <header className="mb-6 flex flex-wrap items-start justify-between gap-4">
      <div className="min-w-0">
        <div className="flex flex-wrap items-center gap-3">
          <h1 className="text-page-title font-semibold text-ink">{title}</h1>
          {badge ? <StatusBadge tone={badge.tone} label={badge.label} /> : null}
        </div>
        {description ? (
          <div className="mt-1 max-w-prose text-ink-secondary">{description}</div>
        ) : null}
      </div>
      {actions ? <div className="flex items-center gap-2">{actions}</div> : null}
    </header>
  );
}
