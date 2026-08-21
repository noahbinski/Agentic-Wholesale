import { getMarketReadiness, getSystemStatus } from "@wholesale-os/api-client";
import { HashDisplay, StatusBadge, dealStatusTone } from "@wholesale-os/ui";

import { load, serverOptions } from "@/lib/api";

/**
 * The persistent context bar.
 *
 * Not decoration. It exists so an operator can never act in the wrong market, or
 * mistake a draft configuration for an active one, or forget that the data in
 * front of them is synthetic. Every item on it answers a question that, answered
 * wrongly, causes a real mistake.
 */
export async function ContextBar() {
  const [statusResult, readinessResult] = await Promise.all([
    load(getSystemStatus(serverOptions())),
    load(getMarketReadiness(serverOptions())),
  ]);

  if (!statusResult.ok) {
    return (
      <div
        role="alert"
        className="sticky top-0 z-10 border-b border-critical/30 bg-critical-subtle px-4 py-2 text-meta text-critical"
      >
        {statusResult.message}
      </div>
    );
  }

  const status = statusResult.data;
  const readiness = readinessResult.ok ? readinessResult.data : null;
  const market = readiness?.market;
  const marketStatus = market?.status ?? "UNCONFIGURED";
  const blockers = readiness?.checklist.blocker_count ?? null;
  const degraded = status.capability_summary.unavailable_count;

  return (
    <div className="sticky top-0 z-10 border-b border-line bg-surface">
      {status.runtime_mode === "DEMO" ? (
        <p className="flex flex-wrap items-center gap-2 border-b border-synthetic/30 bg-synthetic-subtle px-4 py-1.5 text-meta text-synthetic">
          <StatusBadge tone="synthetic" label="Synthetic demo" size="sm" />
          Every record shown is fabricated. Addresses are reserved examples, contact endpoints do not
          resolve, and no route can reach an external service.
        </p>
      ) : null}

      {status.principal.actor_kind === "DEVELOPMENT" ? (
        <p className="border-b border-warning/30 bg-warning-subtle px-4 py-1.5 text-meta text-warning">
          {status.principal.warning}
        </p>
      ) : null}

      <div className="flex flex-wrap items-center gap-x-5 gap-y-1 px-4 py-2 pl-16 lg:pl-4">
        <Item label="Organization">
          {status.organization_display_name ?? status.deployment_name}
        </Item>

        <Item label="Market">
          {market?.metro_name ?? market?.state_code ?? "Not configured"}
        </Item>

        <Item label="Status">
          <StatusBadge
            tone={marketStatus === "APPROVED" ? "success" : dealStatusTone("BLOCKED")}
            label={marketStatus}
            size="sm"
            description={
              marketStatus === "APPROVED"
                ? "Activated."
                : "Not activated. Operations that require an active market are unavailable."
            }
          />
        </Item>

        <Item label="Configuration">
          <span className="inline-flex items-baseline gap-1.5">
            <span className="wos-mono">v{market?.configuration_version ?? "—"}</span>
            <HashDisplay value={market?.configuration_sha256 ?? null} length={10} />
          </span>
        </Item>

        <Item label="Role">{status.principal.roles[0] ?? "None"}</Item>

        <Item label="Mode">
          <StatusBadge
            tone={status.runtime_mode === "PRODUCTION" ? "action" : "info"}
            label={status.runtime_mode}
            size="sm"
          />
        </Item>

        {blockers !== null && blockers > 0 ? (
          <Item label="Blockers">
            <a href="/market/readiness" className="font-medium text-critical underline">
              {blockers} unresolved
            </a>
          </Item>
        ) : null}

        {degraded > 0 ? (
          <Item label="Capability">
            <a href="/system/capabilities" className="font-medium text-warning underline">
              {degraded} unavailable
            </a>
          </Item>
        ) : null}
      </div>
    </div>
  );
}

function Item({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="flex items-baseline gap-1.5 text-meta">
      <span className="text-ink-tertiary">{label}</span>
      <span className="font-medium text-ink">{children}</span>
    </div>
  );
}
