import { listApprovals } from "@wholesale-os/api-client";

import { GatedSurface } from "@/components/gated-surface";
import { serverOptions } from "@/lib/api";

export const metadata = { title: "Approvals — Agentic Wholesale" };

export default function ApprovalsPage() {
  return (
    <GatedSurface
      title="Approvals"
      description="Human decisions bound to exact artifact hashes."
      whatYouWouldSee="Requested actions, the exact artifact and hash each binds to, the requesting stage and user, the required role, separation-of-duties status, expiry, what changed since any prior version, and the reviewer checklist."
      loader={() => listApprovals(serverOptions())}
      notes={[
        {
          heading: "Why an approval binds to a hash",
          body: (
            <>
              <p>
                An approval is a statement about specific bytes. If the artifact changes after
                approval, the approval no longer describes what would happen, so it is invalidated
                rather than carried forward.
              </p>
              <p className="mt-2">
                This is why editing an outreach draft invalidates its approval, why a changed comp
                input expires an exception, and why a configuration change invalidates a market
                activation.
              </p>
            </>
          ),
        },
        {
          heading: "Why a model can never appear here",
          body: (
            <p>
              The orchestrator holds no standing role and no approval authority. An approval record
              names a human identity, the authentication assurance at the moment of approval, and
              the hash it binds to. There is no code path that can populate those from a model
              output.
            </p>
          ),
        },
      ]}
    />
  );
}
