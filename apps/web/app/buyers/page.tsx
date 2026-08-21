import { listBuyers } from "@wholesale-os/api-client";

import { GatedSurface } from "@/components/gated-surface";
import { serverOptions } from "@/lib/api";

export const metadata = { title: "Buyers — Agentic Wholesale" };

export default function BuyersPage() {
  return (
    <GatedSurface
      title="Buyer graph"
      description="Buyer records, buy boxes, funding evidence, liquidity, and disposition."
      whatYouWouldSee="Buyer records with verification state computed from its elements rather than trusted as a flag, buy boxes with staleness countdowns, proof-of-funds expiry and verification method, the liquidity heat map by cell, and the offer matrix ranked by expected close."
      loader={() => listBuyers(serverOptions())}
      surfaceContract="Never allows: presenting an unverified buyer as verified; ranking by headline price alone; any protected-characteristic or proxy input to matching; marketing as owner where title was not taken — the control is absent, not disabled."
      notes={[
        {
          heading: "Why verification is computed, never stored as a flag",
          body: (
            <>
              <p>
                A VERIFIED badge that can be set by hand is a badge that will be set by hand. Buyer
                verification is derived from its underlying elements — current proof of funds, a
                fresh buy box, recorded performance — and the screen shows those elements alongside
                the verdict.
              </p>
              <p className="mt-2">
                A stale proof of funds therefore removes a buyer from liquidity depth automatically,
                without anyone remembering to un-tick something.
              </p>
            </>
          ),
        },
        {
          heading: "Why the highest offer is not the recommendation",
          body: (
            <p>
              The offer matrix ranks by expected close, weighing net proceeds, certainty, deposit,
              funding, timeline, and retrade risk. The headline price stays visible on every row, so
              an operator can see exactly what they are trading away — but sorting by it alone is not
              the default and is not the recommendation.
            </p>
          ),
        },
      ]}
    />
  );
}
