import Link from "next/link";

import { getSetupChecklist } from "@wholesale-os/api-client";
import { Panel, StatusBadge, setupStepTone } from "@wholesale-os/ui";

import { PageHeader, UnavailableSurface } from "@/components/unavailable";
import { load, serverOptions } from "@/lib/api";

export const metadata = { title: "Setup — Agentic Wholesale" };

/**
 * Setup.
 *
 * Every state on this page is recomputed from live capability. There is no
 * stored "setup complete" flag, because a flag survives the database it was
 * describing going away.
 *
 * There is also no final "Setup complete" milestone. A user can finish every
 * technical step while the operating system correctly remains blocked, and a
 * green tick that implied otherwise would be teaching the wrong lesson.
 */
export default async function SetupPage() {
  const result = await load(getSetupChecklist(serverOptions()));

  if (!result.ok) {
    return (
      <>
        <PageHeader title="Setup" />
        <UnavailableSurface
          surface="Setup"
          result={result}
          whatYouWouldSee="The setup milestones and what remains to connect."
        />
      </>
    );
  }

  const checklist = result.data;

  return (
    <>
      <PageHeader
        title="Setup"
        description="What this installation has, what it is missing, and what that costs you."
        badge={{ tone: "info", label: checklist.milestone.replaceAll("_", " ") }}
      />

      <Panel title="Milestone" className="mb-6">
        <ol className="flex flex-wrap gap-1.5">
          {checklist.milestones.map((milestone) => {
            const reached = checklist.milestones.indexOf(checklist.milestone) >= checklist.milestones.indexOf(milestone);
            const current = milestone === checklist.milestone;
            return (
              <li key={milestone}>
                <span
                  className={[
                    "inline-flex items-center rounded-sm border px-2 py-0.5 text-meta",
                    current
                      ? "border-action/30 bg-action-subtle font-medium text-action"
                      : reached
                        ? "border-success/25 bg-success-subtle text-success"
                        : "border-line bg-surface-sunken text-ink-tertiary",
                  ].join(" ")}
                  aria-current={current ? "step" : undefined}
                >
                  {milestone.replaceAll("_", " ").toLowerCase()}
                </span>
              </li>
            );
          })}
        </ol>
        <p className="mt-3 max-w-prose border-t border-line pt-3 text-meta text-ink-secondary">
          {checklist.note}
        </p>
      </Panel>

      <Panel
        title="Steps"
        description={`${checklist.complete_count} of ${checklist.total_count} complete.`}
      >
        <ol className="divide-y divide-line">
          {checklist.steps.map((step, index) => {
            const tone = setupStepTone(step.state);
            return (
              <li key={step.step_id} className="flex flex-wrap gap-4 py-4 first:pt-0 last:pb-0">
                <span
                  aria-hidden="true"
                  className="mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full border border-line text-meta text-ink-secondary"
                >
                  {index + 1}
                </span>
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <h3 className="text-body font-medium text-ink">{step.title}</h3>
                    <StatusBadge tone={tone.tone} label={tone.label} size="sm" />
                  </div>
                  <p className="mt-0.5 text-meta text-ink-secondary">{step.summary}</p>
                  <p className="mt-1 max-w-prose text-ink">{step.detail}</p>

                  {step.blocking_capabilities.length ? (
                    <p className="mt-1.5 flex flex-wrap items-center gap-1.5 text-meta">
                      <span className="text-ink-secondary">Blocked by</span>
                      {step.blocking_capabilities.map((capability) => (
                        <code
                          key={capability}
                          className="wos-mono rounded-sm border border-line bg-surface-sunken px-1.5 py-0.5 text-ink-secondary"
                        >
                          {capability}
                        </code>
                      ))}
                    </p>
                  ) : null}

                  <p className="mt-2">
                    <Link href={step.route} className="text-meta text-info underline">
                      Open {step.title.toLowerCase()}
                    </Link>
                  </p>
                </div>
              </li>
            );
          })}
        </ol>
      </Panel>

      {checklist.warnings.length ? (
        <Panel title="Startup warnings" tone="warning" className="mt-6">
          <ul className="space-y-1">
            {checklist.warnings.map((warning) => (
              <li key={warning} className="text-warning">
                {warning}
              </li>
            ))}
          </ul>
        </Panel>
      ) : null}
    </>
  );
}
