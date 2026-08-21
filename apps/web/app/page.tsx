import Link from "next/link";

import {
  getMarketReadiness,
  getSetupChecklist,
  getSystemStatus,
  listSources,
} from "@wholesale-os/api-client";
import {
  HashDisplay,
  Panel,
  StatusBadge,
  UnknownValue,
  capabilityTone,
  checklistTone,
  sourceStatusTone,
} from "@wholesale-os/ui";

import { PageHeader } from "@/components/unavailable";
import { load, serverOptions } from "@/lib/api";

/**
 * Operations overview.
 *
 * Answers four questions in under ten seconds: is the installation healthy, is a
 * market active, what needs a human, and what is the next permitted action.
 *
 * Deliberately absent: a lead-volume hero metric, a records-scraped counter, and
 * any "run everything" control. Counts appear with their denominators or not at
 * all.
 */
export default async function OverviewPage() {
  const [statusResult, readinessResult, sourcesResult, setupResult] = await Promise.all([
    load(getSystemStatus(serverOptions())),
    load(getMarketReadiness(serverOptions())),
    load(listSources(serverOptions())),
    load(getSetupChecklist(serverOptions())),
  ]);

  const status = statusResult.ok ? statusResult.data : null;
  const readiness = readinessResult.ok ? readinessResult.data : null;
  const sources = sourcesResult.ok ? sourcesResult.data : null;
  const setup = setupResult.ok ? setupResult.data : null;

  const fresh = setup?.milestone === "APPLICATION_BOOTSTRAPPED";

  return (
    <>
      <PageHeader
        title="Operations overview"
        description={
          fresh
            ? "This installation has not been configured. No market, source, outreach, or offer capability is active."
            : "Installation health, market status, and what currently needs a human."
        }
      />

      {/* 1. System readiness strip */}
      <Panel
        title="System readiness"
        description="Each dependency, resolved from what is actually connected."
        className="mb-6"
      >
        {status ? (
          <ul className="grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
            {status.unavailable.length === 0 ? (
              <li className="text-ink-secondary">Every declared capability is available.</li>
            ) : null}
            {[...status.capability_summary.usable]
              .map((capability) => ({ capability, state: "AVAILABLE" }))
              .concat(
                status.unavailable.map((c) => ({ capability: c.capability, state: c.state })),
              )
              .map(({ capability, state }) => {
                const tone = capabilityTone(state);
                return (
                  <li
                    key={capability}
                    className="flex items-center justify-between gap-2 rounded-sm border border-line px-2 py-1.5"
                  >
                    <code className="wos-mono truncate text-ink">{capability}</code>
                    <StatusBadge
                      tone={tone.tone}
                      label={tone.label}
                      size="sm"
                      description={tone.meaning}
                    />
                  </li>
                );
              })}
          </ul>
        ) : (
          <p className="text-critical">{statusResult.ok ? null : statusResult.message}</p>
        )}
        <p className="mt-3 border-t border-line pt-3 text-meta text-ink-secondary">
          <Link href="/system/capabilities" className="text-info underline">
            Open the capability register
          </Link>{" "}
          for the reason, the required adapter, and the remediation for each one.
        </p>
      </Panel>

      <div className="grid gap-6 lg:grid-cols-2">
        {/* 2. Active market card */}
        <Panel
          title="Market"
          description="Activation status and the exact configuration it binds to."
          tone={readiness?.gate.passed ? "success" : "critical"}
        >
          {readiness ? (
            <dl className="space-y-2">
              <Row term="Market">
                {readiness.market.metro_name ?? readiness.market.state_code ?? "Not configured"}
              </Row>
              <Row term="Status">
                <StatusBadge
                  tone={readiness.market.status === "APPROVED" ? "success" : "critical"}
                  label={readiness.market.status ?? "UNCONFIGURED"}
                  size="sm"
                />
              </Row>
              <Row term="Configuration">
                <span className="inline-flex items-baseline gap-2">
                  <span className="wos-mono">v{readiness.market.configuration_version ?? "—"}</span>
                  <HashDisplay value={readiness.market.configuration_sha256} />
                </span>
              </Row>
              <Row term="Activated">
                <UnknownValue reason="No activation record exists; activation requires an approval service and a durable runtime." />
              </Row>
              <Row term="Readiness">
                {readiness.checklist.satisfied_count} of {readiness.checklist.total_count} checks
                satisfied
                {readiness.checklist.blocker_count > 0 ? (
                  <>
                    {" · "}
                    <span className="font-medium text-critical">
                      {readiness.checklist.blocker_count} unresolved
                    </span>
                  </>
                ) : null}
              </Row>
            </dl>
          ) : (
            <p className="text-ink-secondary">{readinessResult.ok ? null : readinessResult.message}</p>
          )}

          {readiness && readiness.gate.reason_codes.length ? (
            <div className="mt-3 border-t border-line pt-3">
              <p className="text-meta font-medium tracking-wide text-ink-secondary uppercase">
                Blocking reasons
              </p>
              <ul className="mt-1 flex flex-wrap gap-1.5">
                {[...new Set(readiness.gate.reason_codes)].map((code) => (
                  <li key={code}>
                    <code className="wos-mono rounded-sm border border-critical/25 bg-critical-subtle px-1.5 py-0.5 text-critical">
                      {code}
                    </code>
                  </li>
                ))}
              </ul>
            </div>
          ) : null}

          {readiness ? (
            <p className="mt-3">
              <Link href="/market/readiness" className="text-info underline">
                Open the market console
              </Link>
            </p>
          ) : null}
        </Panel>

        {/* 3. Attention queue */}
        <Panel
          title="Needs a human"
          description="Only items this installation can actually evidence."
        >
          {readiness ? (
            <ul className="space-y-2">
              {readiness.checklist.items
                .filter((item) => item.state === "BLOCKED" || item.state === "UNRESOLVED")
                .slice(0, 7)
                .map((item) => {
                  const tone = checklistTone(item.state);
                  return (
                    <li key={item.item_id} className="flex flex-wrap items-start gap-2">
                      <StatusBadge tone={tone.tone} label={tone.label} size="sm" />
                      <div className="min-w-0 flex-1">
                        <p className="text-ink">{item.label}</p>
                        <p className="text-meta text-ink-secondary">
                          {item.owner_role} · {item.detail}
                        </p>
                      </div>
                    </li>
                  );
                })}
            </ul>
          ) : null}

          <div className="mt-3 border-t border-line pt-3 text-meta text-ink-secondary">
            <p>
              Approvals, quarantined runs, expiring eligibility decisions, and deadline warnings
              live in canonical operational state. That store is not connected, so none of them
              can be listed here — this list is not empty, it is partial, and it says so.
            </p>
          </div>
        </Panel>

        {/* 4. Operational funnel */}
        <Panel title="Pipeline" description="Counts by canonical deal state, with denominators.">
          <p className="text-ink-secondary">
            Deal-state counts require canonical operational state.
          </p>
          <p className="mt-2 text-meta text-ink-secondary">
            No count is shown rather than a zero. Zero deals and no connected record store look
            identical on a dashboard and mean opposite things.
          </p>
          <p className="mt-3">
            <Link href="/setup/integrations" className="text-info underline">
              Connect a database
            </Link>
          </p>
        </Panel>

        {/* 5. Source spend and governance */}
        <Panel title="Sources" description="Governance state now; spend when a store is connected.">
          {sources ? (
            <>
              <ul className="space-y-1.5">
                {sources.sources.map((source) => {
                  const tone = sourceStatusTone(source.operational_status);
                  return (
                    <li key={source.source_id} className="flex flex-wrap items-center gap-2">
                      <StatusBadge tone={tone.tone} label={tone.label} size="sm" />
                      <Link
                        href={`/sources/${encodeURIComponent(source.source_id)}`}
                        className="wos-mono truncate text-info underline"
                      >
                        {source.source_id}
                      </Link>
                      <span className="text-meta text-ink-secondary">
                        tier {source.risk_tier}
                      </span>
                    </li>
                  );
                })}
              </ul>
              <dl className="mt-3 border-t border-line pt-3 text-meta">
                <div className="flex gap-2">
                  <dt className="text-ink-secondary">Current spend</dt>
                  <dd>
                    <UnknownValue reason="Spend is recorded against source runs in canonical state, which is not connected." />
                  </dd>
                </div>
                <div className="mt-1 flex gap-2">
                  <dt className="text-ink-secondary">Next scheduled run</dt>
                  <dd className="text-ink-tertiary">
                    None. Scheduling requires a durable workflow runtime.
                  </dd>
                </div>
              </dl>
            </>
          ) : null}
        </Panel>
      </div>

      {/* 6. Next permitted action */}
      {setup ? (
        <Panel title="Next permitted action" className="mt-6" tone="action">
          {(() => {
            const next = setup.steps.find(
              (step) => step.state === "NOT_STARTED" || step.state === "IN_PROGRESS",
            );
            if (!next) {
              return (
                <p className="text-ink">
                  Every setup step this installation can complete is complete. Remaining work
                  requires evidence from outside the application.
                </p>
              );
            }
            return (
              <>
                <p className="text-body font-medium text-ink">{next.title}</p>
                <p className="mt-1 max-w-prose text-ink-secondary">{next.detail}</p>
                <p className="mt-3">
                  <Link
                    href={next.route}
                    className="inline-flex rounded-sm bg-action px-3 py-1.5 font-medium text-ink-inverse hover:bg-action-hover"
                  >
                    {next.title}
                  </Link>
                </p>
              </>
            );
          })()}
          <p className="mt-4 border-t border-line pt-3 text-meta text-ink-secondary">
            There is no control here that runs the pipeline. Every operational action belongs to a
            stage, and every stage checks its own gates.
          </p>
        </Panel>
      ) : null}
    </>
  );
}

function Row({ term, children }: { term: string; children: React.ReactNode }) {
  return (
    <div className="flex flex-wrap items-baseline gap-2">
      <dt className="w-32 shrink-0 text-meta text-ink-secondary">{term}</dt>
      <dd className="min-w-0 flex-1 text-ink">{children}</dd>
    </div>
  );
}
