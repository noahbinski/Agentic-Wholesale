import { listAuditEvents } from "@wholesale-os/api-client";
import { Panel } from "@wholesale-os/ui";

import { GatedSurface } from "@/components/gated-surface";
import { serverOptions } from "@/lib/api";

export const metadata = { title: "Audit and trace — Agentic Wholesale" };

/**
 * Audit and Semantic Trace.
 *
 * The surface contract calls this one "the product": a system whose decisions
 * cannot be traced is not auditable regardless of how well it performs. It is
 * also the surface most dependent on canonical state, so with nothing connected
 * it is honest about being empty rather than showing a partial chain.
 */
export default function AuditPage() {
  return (
    <>
      <GatedSurface
        title="Audit and semantic trace"
        description="The chain from any displayed value back to the source record and raw object that produced it."
        whatYouWouldSee="Every state transition with its trigger, actor, and reason codes; every model and tool call with its cost; every approval and override; and the audit hash chain with a gap indicator."
        loader={() => listAuditEvents(serverOptions())}
        surfaceContract="Never allows editing or deleting an audit record — the database rejects it, and the UI does not offer it."
      />

      <Panel title="The chain this surface renders" className="mt-6">
        <ol className="max-w-prose space-y-1.5 text-ink">
          {[
            "output field",
            "calculation or model version",
            "stage contract section",
            "policy and configuration version",
            "input artifact",
            "source record",
            "raw object and hash",
            "human approval or override",
          ].map((node, index) => (
            <li key={node} className="flex items-baseline gap-2">
              <span aria-hidden="true" className="wos-mono text-ink-tertiary">
                {index === 0 ? " " : "→"}
              </span>
              <code className="wos-mono">{node}</code>
            </li>
          ))}
        </ol>
        <p className="mt-3 border-t border-line pt-3 max-w-prose text-meta text-ink-secondary">
          Every material number in this console carries a provenance affordance that leads here.
          Where the chain cannot be composed, the trace shows the gap honestly rather than inferring
          a hidden value — an incomplete chain that says so is useful; one that quietly fills in a
          plausible link is not.
        </p>
      </Panel>

      <Panel title="Chain verification" className="mt-6" tone="warning">
        <p className="max-w-prose text-ink">
          Chain status is not reported as valid merely because records loaded. Verification compares
          expected and actual hashes across the sequence and reports the last verified position, any
          gaps, and the verification timestamp.
        </p>
        <p className="mt-2 max-w-prose text-meta text-ink-secondary">
          With no audit ledger connected there is no chain to verify, so no status is claimed.
        </p>
      </Panel>
    </>
  );
}
