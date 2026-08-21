import { Panel } from "@wholesale-os/ui";

import { PageHeader } from "@/components/unavailable";

export const metadata = { title: "Transactions — Agentic Wholesale" };

/**
 * Transaction Timeline.
 *
 * Deliberately does not call an endpoint: the surface is per-deal, and there are
 * no deals in canonical state to list. Fabricating a list page for a per-deal
 * surface would be inventing structure that does not exist.
 */
export default function TransactionsPage() {
  return (
    <>
      <PageHeader
        title="Transactions"
        description="Title, diligence, funding, deadlines, settlement, and wire controls — per deal."
      />

      <Panel title="Not available" tone="warning" className="mb-6">
        <p className="max-w-prose text-ink">
          The transaction timeline is a per-deal surface reached from a deal dossier. There are no
          deals in canonical operational state because no database is connected, so there is nothing
          to list.
        </p>
      </Panel>

      <div className="grid gap-6 lg:grid-cols-2">
        <Panel title="Wire controls" tone="critical">
          <p className="max-w-prose text-ink">
            This platform does not store wire or bank details, so it cannot display them — not to
            any role, at any assurance level, on any screen.
          </p>
          <p className="mt-2 max-w-prose text-ink-secondary">
            What the surface does provide is a prominent lock state, a lock control, and the closing
            partner's callback number drawn from a separately verified registry, so that the correct
            number is the easy one to reach for. Releasing a lock requires the finance owner and a
            recorded callback; funding cannot be recorded while locked.
          </p>
        </Panel>

        <Panel title="Settlement approval">
          <p className="max-w-prose text-ink">
            Settlement reconciliation is line by line against signed agreements, with expected,
            actual, and variance for each cost category, and the source document hashes.
          </p>
          <p className="mt-2 max-w-prose text-ink-secondary">
            Approval is a human-only action. There is no automated path that approves a settlement,
            and an unexplained variance above threshold blocks rather than warns.
          </p>
        </Panel>
      </div>
    </>
  );
}
