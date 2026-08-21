import { getCapabilities, getSystemStatus, getVersions } from "@wholesale-os/api-client";
import { DefinitionRow, Panel, StatusBadge } from "@wholesale-os/ui";

import { PageHeader, UnavailableSurface } from "@/components/unavailable";
import { load, serverOptions } from "@/lib/api";

export const metadata = { title: "About — Agentic Wholesale" };

/**
 * What this installation is, and what it is not.
 *
 * The "not connected" list is the more useful half of this page. Anyone
 * evaluating whether this system can do something should be able to find the
 * honest answer here rather than by clicking around until a button fails.
 */
export default async function AboutPage() {
  const [statusResult, versionsResult, capabilitiesResult] = await Promise.all([
    load(getSystemStatus(serverOptions())),
    load(getVersions(serverOptions())),
    load(getCapabilities(serverOptions())),
  ]);

  if (!statusResult.ok) {
    return (
      <>
        <PageHeader title="About" />
        <UnavailableSurface
          surface="About"
          result={statusResult}
          whatYouWouldSee="Versions, workspace, runtime mode, and connected adapters."
        />
      </>
    );
  }

  const status = statusResult.data;
  const versions = versionsResult.ok ? versionsResult.data : null;
  const unavailable = capabilitiesResult.ok
    ? capabilitiesResult.data.capabilities.filter(
        (c) => c.state !== "AVAILABLE" && c.state !== "DEGRADED",
      )
    : [];

  return (
    <>
      <PageHeader
        title="About this installation"
        description="An operator console over a human-governed wholesaling operating system."
        badge={{ tone: status.runtime_mode === "PRODUCTION" ? "action" : "info", label: status.runtime_mode }}
      />

      <div className="grid gap-6 lg:grid-cols-2">
        <Panel title="Runtime">
          <dl>
            <DefinitionRow term="Runtime mode">{status.runtime_mode}</DefinitionRow>
            <DefinitionRow term="Environment">{status.app_env}</DefinitionRow>
            <DefinitionRow term="Authentication">{status.auth_mode}</DefinitionRow>
            <DefinitionRow term="Secret backend">{status.secret_backend}</DefinitionRow>
            <DefinitionRow term="Deployment">{status.deployment_name}</DefinitionRow>
            <DefinitionRow term="Workspace root" mono>
              {status.workspace_root}
            </DefinitionRow>
          </dl>
        </Panel>

        <Panel title="Versions">
          {versions ? (
            <dl>
              <DefinitionRow term="Application">{versions.app}</DefinitionRow>
              <DefinitionRow term="API">{versions.api}</DefinitionRow>
              <DefinitionRow term="Engine" mono>
                {versions.engine}
              </DefinitionRow>
              <DefinitionRow term="Calculation" mono>
                {versions.calculation_version}
              </DefinitionRow>
              <DefinitionRow term="Git commit" mono>
                {versions.git_commit ?? "unknown"}
              </DefinitionRow>
              <DefinitionRow term="Working tree">
                {versions.git_working_tree_dirty === null ? (
                  "unknown"
                ) : versions.git_working_tree_dirty ? (
                  <span className="text-warning">modified</span>
                ) : (
                  <span className="text-success">clean</span>
                )}
              </DefinitionRow>
              <DefinitionRow term="Schemas">{versions.schema_count}</DefinitionRow>
            </dl>
          ) : null}
        </Panel>
      </div>

      <Panel title="What is not connected" className="mt-6" tone="warning">
        {unavailable.length ? (
          <ul className="divide-y divide-line">
            {unavailable.map((capability) => (
              <li key={capability.capability} className="py-2.5 first:pt-0 last:pb-0">
                <div className="flex flex-wrap items-center gap-2">
                  <code className="wos-mono font-medium text-ink">{capability.capability}</code>
                  <StatusBadge tone="neutral" label={capability.state.replaceAll("_", " ")} size="sm" />
                  {capability.required_adapter ? (
                    <span className="text-meta text-ink-tertiary">
                      needs {capability.required_adapter}
                    </span>
                  ) : null}
                </div>
                <p className="mt-0.5 max-w-prose text-meta text-ink-secondary">
                  {capability.operational_consequence}
                </p>
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-ink">Every declared capability is connected.</p>
        )}
      </Panel>

      <Panel title="What this application does not do" className="mt-6">
        <ul className="max-w-prose list-disc space-y-1.5 pl-5 text-ink">
          <li>
            It performs no calculation of its own. Every number is produced by the deterministic
            engine and formatted here.
          </li>
          <li>
            It holds no second copy of a market fact, policy value, calculation, approval, buyer
            fact, workflow state, or audit record.
          </li>
          <li>
            It renders no override for a hard gate, no arbitrary Actor runner, no bulk send, no
            model-initiated action, and no wire or bank detail.
          </li>
          <li>It never pushes a configuration change to a remote repository.</li>
          <li>
            It ships no approved market or strategy. The default configuration is blank, draft, and
            blocked until an operator supplies and validates their own.
          </li>
        </ul>
      </Panel>
    </>
  );
}
