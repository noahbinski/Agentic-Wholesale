import { getOutreachQueue } from "@wholesale-os/api-client";
import { DoesNotExistNotice, Panel } from "@wholesale-os/ui";

import { GatedSurface } from "@/components/gated-surface";
import { serverOptions } from "@/lib/api";

export const metadata = { title: "Outreach queue — Agentic Wholesale" };

/**
 * Outreach Queue.
 *
 * Gated behind the Phase 1 release requirement on purpose. Building a contact
 * surface before the audit and trace surfaces produces a system that can contact
 * people before it can explain why it contacted them.
 */
export default function OutreachPage() {
  return (
    <>
      <GatedSurface
        title="Outreach queue"
        description="Eligibility, drafts, disclosures, approval, and opt-out. Nothing can be sent from this installation."
        whatYouWouldSee="Per contact and channel: the eligibility state with its expiry countdown, the full consent and suppression reason path, the approved draft with disclosure blocks visually distinct from the editable zone, the send window, the frequency count against cap, the idempotency key, and the human approval control."
        loader={() => getOutreachQueue(serverOptions())}
        surfaceContract="Never allows: editing a disclosure block; sending without a current eligibility decision — the control disables when it expires and the queue item returns to Stage 07; bulk send; any blocked channel; queueing a message with an unresolved merge field. Must provide: a single, always-available opt-out control that suppresses the entity across every channel immediately, before anything else."
      />

      <Panel title="Controls that do not exist" className="mt-6" tone="critical">
        <div className="grid gap-3 sm:grid-cols-2">
          <DoesNotExistNotice
            what="Bulk send"
            why="There is no multi-select and no send-all. Each dispatch is one human decision against one recipient with a fresh preflight."
          />
          <DoesNotExistNotice
            what="Send anyway"
            why="An expired eligibility decision removes the send control and returns the item to Stage 07. There is no path that proceeds on stale eligibility."
          />
          <DoesNotExistNotice
            what="Automated SMS and AI voice"
            why="Both are prohibited channels in the market configuration. A prohibited channel is absent from the interface, not disabled within it."
          />
          <DoesNotExistNotice
            what="Disclosure editing"
            why="Disclosure blocks cannot receive focus in edit mode, and the server rejects a rendered body whose disclosure text does not match the approved block."
          />
        </div>
      </Panel>

      <Panel title="Opt-out" className="mt-6">
        <p className="max-w-prose text-ink">
          An opt-out must be recordable at all times, which is precisely why no control for it is
          rendered here. With no durable runtime and no audit ledger, this application cannot
          record a suppression — and a control that appeared to work while recording nothing would
          be the most dangerous element on the page.
        </p>
        <p className="mt-2 max-w-prose text-meta text-ink-secondary">
          Until those are connected, opt-outs are recorded through the documented manual
          suppression procedure in <code className="wos-mono">shared/runbooks/opt_out_handling.md</code>.
        </p>
      </Panel>
    </>
  );
}
