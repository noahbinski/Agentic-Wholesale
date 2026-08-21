import { get } from "@wholesale-os/api-client";
import { DoesNotExistNotice, Panel } from "@wholesale-os/ui";

import { GatedSurface } from "@/components/gated-surface";
import { serverOptions } from "@/lib/api";

export const metadata = { title: "Quarantine — Agentic Wholesale" };

export default function QuarantinePage() {
  return (
    <>
      <GatedSurface
        title="Quarantine"
        description="Whole-batch holds, with the schema diff against the approved snapshot."
        whatYouWouldSee="Per quarantined batch: whole-batch status, the immutable raw snapshot link and its hash, the schema diff, count and hash reconciliation, quality failures, the affected adapter version, and the source owner."
        loader={() => get("/quarantine", serverOptions())}
        surfaceContract="Fails by quarantining the whole batch, preserving the raw snapshot, and showing the schema diff against the approved snapshot."
      />

      <Panel title="Why the whole batch" className="mt-6">
        <p className="max-w-prose text-ink">
          When a provider's output drifts from its approved schema, some records in the batch are
          still parseable. Accepting those and dropping the rest produces a silently biased dataset
          whose bias nobody can see downstream.
        </p>
        <p className="mt-2 max-w-prose text-ink-secondary">
          So the whole batch is held. The raw snapshot is preserved immutably, the diff is recorded,
          and a human decides whether the adapter needs superseding.
        </p>
      </Panel>

      <Panel title="Release is a mutation, not a dismissal" className="mt-6" tone="critical">
        <p className="max-w-prose text-ink">
          Releasing a quarantine requires the source owner, an exact snapshot hash, and recorded
          evidence. The permitted outcomes are: keep quarantined, supersede the adapter or
          configuration through review, or release after authorized evidence.
        </p>
        <div className="mt-3">
          <DoesNotExistNotice
            what="An ignore button"
            why="There is no control that dismisses a quarantine without a recorded decision and an approver. Dismissal without a record is how a drifted schema becomes a permanent silent error."
          />
        </div>
      </Panel>
    </>
  );
}
