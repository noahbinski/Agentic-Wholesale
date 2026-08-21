import { get } from "@wholesale-os/api-client";
import { OperationStepper, Panel } from "@wholesale-os/ui";

import { GatedSurface } from "@/components/gated-surface";
import { serverOptions } from "@/lib/api";

export const metadata = { title: "Source runs — Agentic Wholesale" };

/** The real lifecycle a run passes through, as a timestamped stepper. */
const LIFECYCLE = [
  ["intent", "Intent recorded"],
  ["preflight", "Preflight"],
  ["start", "Provider start reconciled"],
  ["running", "Running"],
  ["terminal", "Provider terminal"],
  ["snapshot", "Snapshot streaming"],
  ["verify", "Count and hash verification"],
  ["contract", "Schema contract test"],
  ["adapter", "Adapter and field policy"],
  ["quality", "Quality checks"],
  ["complete", "Complete or quarantined"],
] as const;

export default function SourceRunsPage() {
  return (
    <>
      <GatedSurface
        title="Source runs"
        description="Run lifecycle, provider references, spend, hashes, and contract test results."
        whatYouWouldSee="Per run: duration, lifecycle state, cost, item count, provider IDs, snapshot hashes, contract result, retry classification, and the idempotency record."
        loader={() => get("/source-runs", serverOptions())}
        surfaceContract="Never allows: running an unresolved Actor; running outside an approved purpose, geography, or terms window; raising a cost cap without the approval matrix; releasing a quarantine without the source owner; any control that would evade a block, CAPTCHA, or access control."
      />

      <Panel
        title="The lifecycle a run reports"
        description="Observed steps with real timestamps. No percentage appears anywhere, because none is measured."
        className="mt-6"
      >
        <OperationStepper
          steps={LIFECYCLE.map(([id, label]) => ({
            id,
            label,
            state: "PENDING" as const,
          }))}
          nextPollAt={null}
          elapsedLabel={null}
        />
        <p className="mt-3 max-w-prose text-meta text-ink-secondary">
          Where progress is genuinely unknowable — a provider that reports nothing until it
          finishes — the display shows elapsed time, the current step, the last provider event, and
          the next reconciliation time. An animation moving toward a completion nobody has observed
          would be a fabrication.
        </p>
      </Panel>

      <Panel title="Unknown is not failed" className="mt-6" tone="warning">
        <p className="max-w-prose text-ink">
          A timed-out start request has an <em>unknown</em> outcome, not a failed one. Retrying it
          blindly starts a second paid run against the same input.
        </p>
        <p className="mt-2 max-w-prose text-ink-secondary">
          The protocol is reserve the idempotency key, reconcile before creating, then record the
          run ID against the key. An uncertain result becomes{" "}
          <code className="wos-mono">NEEDS_RECONCILIATION</code>, and no automatic retry happens.
        </p>
      </Panel>
    </>
  );
}
