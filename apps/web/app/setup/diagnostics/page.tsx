import { getVersions, runDoctor } from "@wholesale-os/api-client";
import { DefinitionRow, OperationStepper, Panel, StatusBadge } from "@wholesale-os/ui";

import { PageHeader, UnavailableSurface } from "@/components/unavailable";
import { load, serverOptions } from "@/lib/api";

export const metadata = { title: "Diagnostics — Agentic Wholesale" };

/**
 * Workspace and engine diagnostics.
 *
 * Runs the real `python -m engine.cli doctor` and shows its findings verbatim.
 * The warning under the result is not boilerplate: a passing doctor is a
 * statement about configuration consistency and nothing else, and operators
 * reliably over-read a green tick.
 */
export default async function DiagnosticsPage() {
  const [doctorResult, versionsResult] = await Promise.all([
    load(runDoctor(serverOptions())),
    load(getVersions(serverOptions())),
  ]);

  if (!doctorResult.ok) {
    return (
      <>
        <PageHeader title="Diagnostics" />
        <UnavailableSurface
          surface="Diagnostics"
          result={doctorResult}
          whatYouWouldSee="Configuration parsing, schema validity, gate consistency, and engine version."
        />
      </>
    );
  }

  const doctor = doctorResult.data;
  const versions = versionsResult.ok ? versionsResult.data : null;
  const errors = doctor.findings.filter((f) => f.severity === "ERROR");
  const warnings = doctor.findings.filter((f) => f.severity === "WARN");

  return (
    <>
      <PageHeader
        title="Diagnostics"
        description="The deterministic engine's own consistency check, run against this workspace."
        badge={{
          tone: doctor.ok ? "success" : "critical",
          label: doctor.ok ? "Consistent" : `${doctor.error_count} error(s)`,
        }}
      />

      <Panel
        title="Result"
        description={`Completed in ${doctor.duration_ms} ms · exit code ${doctor.exit_code}`}
        tone={doctor.ok ? "success" : "critical"}
        className="mb-6"
      >
        <dl>
          <DefinitionRow term="Workspace root" mono>
            {doctor.workspace_root}
          </DefinitionRow>
          <DefinitionRow term="Engine version" mono>
            {doctor.engine_version}
          </DefinitionRow>
          <DefinitionRow term="Schemas validated">{doctor.schema_count}</DefinitionRow>
          <DefinitionRow term="Errors">{doctor.error_count}</DefinitionRow>
          <DefinitionRow term="Warnings">{doctor.warning_count}</DefinitionRow>
          <DefinitionRow term="Ran at" mono>
            {doctor.ran_at}
          </DefinitionRow>
        </dl>

        <p className="mt-4 rounded-sm border border-warning/30 bg-warning-subtle px-3 py-2 text-warning">
          A passing doctor confirms the workspace is internally consistent. It is not evidence that
          a market is legally, contractually, or economically ready to operate. Those are separate
          checks with separate owners.
        </p>
      </Panel>

      {errors.length ? (
        <Panel title="Errors" tone="critical" className="mb-6">
          <ul className="space-y-3">
            {errors.map((finding, index) => (
              <li key={index}>
                <div className="flex flex-wrap items-center gap-2">
                  <StatusBadge tone="critical" label="Error" size="sm" />
                  <code className="wos-mono text-ink">{finding.check}</code>
                </div>
                <p className="mt-1 text-ink">{finding.detail}</p>
              </li>
            ))}
          </ul>
        </Panel>
      ) : null}

      {warnings.length ? (
        <Panel
          title="Warnings"
          description="Not failures. Each one names a condition that blocks something downstream."
          tone="warning"
          className="mb-6"
        >
          <ul className="space-y-3">
            {warnings.map((finding, index) => (
              <li key={index}>
                <div className="flex flex-wrap items-center gap-2">
                  <StatusBadge tone="warning" label="Warning" size="sm" />
                  <code className="wos-mono text-ink">{finding.check}</code>
                </div>
                <p className="mt-1 max-w-prose text-ink">{finding.detail}</p>
              </li>
            ))}
          </ul>
        </Panel>
      ) : null}

      <Panel
        title="What doctor checked"
        description="The real lifecycle, with observed outcomes. No progress bar, because nothing here is measured as a percentage."
        className="mb-6"
      >
        <OperationStepper
          steps={[
            {
              id: "config",
              label: "Required configuration present and parsing",
              state: errors.some((e) => e.check.startsWith("config")) ? "FAILED" : "COMPLETE",
              detail: "Every canonical file the engine names loads as a mapping.",
            },
            {
              id: "schemas",
              label: `JSON Schemas valid (${doctor.schema_count})`,
              state: errors.some((e) => e.check === "schema_valid") ? "FAILED" : "COMPLETE",
              detail: "Each schema compiles and closes additionalProperties.",
            },
            {
              id: "tools",
              label: "Tool allowlist grants no prohibited capability",
              state: errors.some((e) => e.check.startsWith("tool")) ? "FAILED" : "COMPLETE",
              detail: "A never-granted tool cannot appear in any stage's allowlist.",
            },
            {
              id: "actor",
              label: "Unresolved Actor remains blocked",
              state: errors.some((e) => e.check === "unresolved_actor") ? "FAILED" : "COMPLETE",
              detail: "An Actor whose identity is not established cannot be production-enabled.",
            },
            {
              id: "sources",
              label: "No source enabled without a recorded approver",
              state: errors.some((e) => e.check === "source_approval") ? "FAILED" : "COMPLETE",
              detail: "Enablement requires an approver and a review date.",
            },
            {
              id: "costs",
              label: "Cost model reconciled and confirmed",
              state: warnings.some((w) => w.check.startsWith("cost_model")) ? "FAILED" : "COMPLETE",
              detail: warnings.find((w) => w.check === "cost_model_confirmation")?.detail,
              reasonCodes: warnings.some((w) => w.check.startsWith("cost_model"))
                ? ["ECONOMICS.COSTS_NOT_CONFIRMED_BY_TITLE_PARTNER"]
                : undefined,
            },
          ]}
        />
      </Panel>

      {versions ? (
        <Panel title="Versions">
          <dl>
            <DefinitionRow term="Application">{versions.app}</DefinitionRow>
            <DefinitionRow term="API">{versions.api}</DefinitionRow>
            <DefinitionRow term="Engine" mono>
              {versions.engine}
            </DefinitionRow>
            <DefinitionRow term="Calculation version" mono>
              {versions.calculation_version}
            </DefinitionRow>
            <DefinitionRow term="Git commit" mono>
              {versions.git_commit ?? "unknown"}
              {versions.git_working_tree_dirty ? (
                <span className="ml-2 text-warning">working tree modified</span>
              ) : null}
            </DefinitionRow>
          </dl>
        </Panel>
      ) : null}
    </>
  );
}
