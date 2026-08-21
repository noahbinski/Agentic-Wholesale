import { getCapabilities, getSystemStatus } from "@wholesale-os/api-client";
import { CAPABILITY_TONE, CapabilityBanner, Panel, StatusBadge, capabilityTone } from "@wholesale-os/ui";

import { PageHeader, UnavailableSurface } from "@/components/unavailable";
import { load, serverOptions } from "@/lib/api";

export const metadata = { title: "Capabilities — Agentic Wholesale" };

/**
 * The capability register.
 *
 * This is the page an operator opens to find out what this installation can
 * actually do, and it is deliberately blunt about the answer. Each entry states
 * its state, the reason, the adapter it needs, what its absence costs, and how
 * to resolve it.
 */
export default async function CapabilitiesPage() {
  const [capabilitiesResult, statusResult] = await Promise.all([
    load(getCapabilities(serverOptions())),
    load(getSystemStatus(serverOptions())),
  ]);

  if (!capabilitiesResult.ok) {
    return (
      <>
        <PageHeader title="Capabilities" />
        <UnavailableSurface
          surface="The capability register"
          result={capabilitiesResult}
          whatYouWouldSee="Each capability, its state, and its remediation."
        />
      </>
    );
  }

  const { capabilities, resolved_at } = capabilitiesResult.data;
  const status = statusResult.ok ? statusResult.data : null;
  const usable = capabilities.filter((c) => c.state === "AVAILABLE" || c.state === "DEGRADED");
  const unavailable = capabilities.filter((c) => c.state !== "AVAILABLE" && c.state !== "DEGRADED");

  return (
    <>
      <PageHeader
        title="Capabilities"
        description="Resolved from what is connected, never from the presence of a URL or a token."
        badge={{
          tone: usable.length ? "info" : "critical",
          label: `${usable.length} of ${capabilities.length} usable`,
        }}
      />

      {status ? (
        <Panel title="Workflow runtime" className="mb-6" tone="warning">
          <p className="max-w-prose text-ink">{status.workflow_runtime.detail}</p>
          <dl className="mt-3 grid gap-x-6 gap-y-1 text-meta sm:grid-cols-2">
            <Flag term="Durable operations" value={status.workflow_runtime.supports_durable_operations} />
            <Flag term="Signals" value={status.workflow_runtime.supports_signals} />
            <Flag term="Event stream" value={status.workflow_runtime.supports_event_stream} />
            <Flag term="External actions" value={status.workflow_runtime.supports_external_actions} />
          </dl>
        </Panel>
      ) : null}

      <Panel
        title="Vocabulary"
        description="Seven states, because they lead to different actions."
        className="mb-6"
      >
        <dl className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {Object.entries(CAPABILITY_TONE).map(([state, entry]) => (
            <div key={state} className="rounded-sm border border-line p-3">
              <dt>
                <StatusBadge tone={entry.tone} label={entry.label} size="sm" />
              </dt>
              <dd className="mt-1.5 text-meta text-ink-secondary">
                {entry.meaning}
                <code className="mt-1 block wos-mono text-ink-tertiary">{state}</code>
              </dd>
            </div>
          ))}
        </dl>
      </Panel>

      {usable.length ? (
        <Panel title="Available" className="mb-6" tone="success">
          <ul className="divide-y divide-line">
            {usable.map((capability) => {
              const entry = capabilityTone(capability.state);
              return (
                <li key={capability.capability} className="py-3 first:pt-0 last:pb-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <code className="wos-mono font-medium text-ink">{capability.capability}</code>
                    <StatusBadge tone={entry.tone} label={entry.label} size="sm" />
                  </div>
                  <p className="mt-1 max-w-prose text-ink-secondary">{capability.reason}</p>
                  {capability.configured_connection ? (
                    <p className="mt-0.5 wos-mono text-meta text-ink-tertiary">
                      {capability.configured_connection}
                    </p>
                  ) : null}
                </li>
              );
            })}
          </ul>
        </Panel>
      ) : null}

      <div className="space-y-4">
        <h2 className="text-section font-semibold text-ink">Not available</h2>
        {unavailable.map((capability) => (
          <CapabilityBanner key={capability.capability} capability={capability} />
        ))}
      </div>

      <p className="mt-6 text-meta text-ink-tertiary">Resolved at {resolved_at}.</p>
    </>
  );
}

function Flag({ term, value }: { term: string; value: boolean }) {
  return (
    <div className="flex items-center gap-2">
      <dt className="text-ink-secondary">{term}</dt>
      <dd>
        <StatusBadge tone={value ? "success" : "neutral"} label={value ? "Yes" : "No"} size="sm" />
      </dd>
    </div>
  );
}
