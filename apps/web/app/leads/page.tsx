import Link from "next/link";

import { listLeads } from "@wholesale-os/api-client";
import {
  FactKindBadge,
  Panel,
  RangeValue,
  SourceConflictPanel,
  StatusBadge,
  dealStatusTone,
} from "@wholesale-os/ui";

import { PageHeader, UnavailableSurface } from "@/components/unavailable";
import { load, serverOptions } from "@/lib/api";

export const metadata = { title: "Lead inbox — Agentic Wholesale" };

/**
 * Lead Inbox.
 *
 * Four properties this screen must have, all visible in the markup below:
 *
 * - source disagreement is preserved, never reconciled into a tidier row;
 * - a hypothesis is styled and labelled unlike a fact, and says it is not an input;
 * - a hard-gate failure shows *no score*, not a zero;
 * - a blocked lead stays in the list with its reason, rather than vanishing.
 *
 * Filters here are structural. Anything based on or proxying a protected
 * characteristic has no representation: not in the UI, not in the query string,
 * not in the API.
 */
export default async function LeadsPage() {
  const result = await load(listLeads(serverOptions()));

  if (!result.ok) {
    return (
      <>
        <PageHeader title="Lead inbox" />
        <UnavailableSurface
          surface="The lead inbox"
          result={result}
          whatYouWouldSee="One row per canonical property, with source conflict, evidence state, eligibility, liquidity, and the work required."
        />
      </>
    );
  }

  const inbox = result.data;

  return (
    <>
      <PageHeader
        title="Lead inbox"
        description={inbox.note}
        badge={{ tone: "synthetic", label: "Synthetic" }}
      />

      <Panel
        title="Counts"
        description={`As of ${inbox.as_of}. Every rate carries its denominator.`}
        className="mb-6"
      >
        <dl className="flex flex-wrap gap-x-8 gap-y-2">
          {Object.entries(inbox.denominators).map(([key, value]) => (
            <div key={key}>
              <dt className="text-meta text-ink-secondary">{key.replaceAll("_", " ")}</dt>
              <dd className="wos-mono text-section font-semibold text-ink">{value}</dd>
            </div>
          ))}
        </dl>
        <p className="mt-3 border-t border-line pt-3 text-meta text-ink-secondary">
          Blocked properties are counted here and listed below. Removing them from the count would
          make the funnel look cleaner and make a wrong filter invisible.
        </p>
      </Panel>

      <div className="space-y-4">
        {inbox.rows.map((row) => {
          const blocked = !row.gates.passed;
          return (
            <article
              key={row.property_id}
              className="wos-panel border-l-2"
              style={undefined}
              data-blocked={blocked ? "true" : "false"}
            >
              <header className="flex flex-wrap items-start justify-between gap-3 border-b border-line px-4 py-3">
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <h2 className="text-body font-semibold text-ink">{row.address}</h2>
                    <StatusBadge
                      tone={dealStatusTone(row.deal_status)}
                      label={row.deal_status}
                      size="sm"
                    />
                    {row.conflict.present ? (
                      <StatusBadge tone="warning" label="Sources disagree" size="sm" />
                    ) : null}
                  </div>
                  <p className="mt-0.5 flex flex-wrap gap-x-3 text-meta text-ink-secondary">
                    <code className="wos-mono">{row.property_id}</code>
                    <code className="wos-mono">{row.deal_id}</code>
                    <span>{row.property_type}</span>
                    <span>stage {row.stage}</span>
                  </p>
                </div>

                <div className="text-right">
                  {row.score ? (
                    <>
                      <p className="wos-mono text-section font-semibold text-ink">
                        {row.score.value}
                      </p>
                      <p className="text-meta text-ink-secondary">
                        band {row.score.band} · {row.score.model_version}
                      </p>
                    </>
                  ) : (
                    <>
                      <p className="text-body font-medium text-ink-tertiary">No score</p>
                      <p className="max-w-56 text-meta text-ink-secondary">
                        {row.score_absent_reason}
                      </p>
                    </>
                  )}
                </div>
              </header>

              <div className="grid gap-4 px-4 py-3 lg:grid-cols-2">
                <div>
                  <SourceConflictPanel assertions={row.sources} conflict={row.conflict} />
                </div>

                <div className="space-y-3">
                  <div className="grid gap-3 sm:grid-cols-2">
                    <div>
                      <p className="text-meta font-medium tracking-wide text-ink-secondary uppercase">
                        ARV
                      </p>
                      <div className="mt-1">
                        {row.arv.fact_kind === "UNKNOWN" ? (
                          <RangeValue unknownReason={row.arv.reason} />
                        ) : (
                          <RangeValue
                            low={row.arv.low}
                            base={row.arv.base}
                            high={row.arv.high}
                            unit="USD"
                            confidence={row.arv.confidence}
                            basis={row.arv.basis}
                          />
                        )}
                      </div>
                    </div>
                    <div>
                      <p className="text-meta font-medium tracking-wide text-ink-secondary uppercase">
                        Repairs
                      </p>
                      <div className="mt-1">
                        {row.repairs.fact_kind === "UNKNOWN" ? (
                          <RangeValue unknownReason={row.repairs.reason} />
                        ) : (
                          <RangeValue
                            low={row.repairs.low}
                            base={row.repairs.base}
                            high={row.repairs.high}
                            unit="USD"
                            confidence={row.repairs.confidence}
                            basis={row.repairs.basis}
                          />
                        )}
                      </div>
                    </div>
                  </div>

                  {row.signals.facts.length ? (
                    <div>
                      <p className="text-meta font-medium tracking-wide text-ink-secondary uppercase">
                        Facts
                      </p>
                      <ul className="mt-1 space-y-1">
                        {row.signals.facts.map((fact, index) => (
                          <li key={index} className="flex flex-wrap items-center gap-2">
                            <FactKindBadge kind="FACT" />
                            <span className="text-ink">{fact.value}</span>
                            <span className="text-meta text-ink-tertiary">
                              {fact.evidence_tier} · {fact.source_ref}
                            </span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  ) : null}

                  {row.signals.hypotheses.length ? (
                    /* Visually separate block. A hypothesis must never sit in the
                       same list as a fact, at the same weight, in the same colour. */
                    <div className="rounded-sm border border-dashed border-warning/40 bg-warning-subtle p-2">
                      <p className="text-meta font-medium tracking-wide text-warning uppercase">
                        Hypotheses — not evidence
                      </p>
                      <ul className="mt-1 space-y-1">
                        {row.signals.hypotheses.map((hypothesis, index) => (
                          <li key={index}>
                            <div className="flex flex-wrap items-center gap-2">
                              <FactKindBadge kind="HYPOTHESIS" />
                              <span className="text-ink italic">{hypothesis.value}</span>
                            </div>
                            <p className="mt-0.5 text-meta text-ink-secondary">
                              {hypothesis.basis} Never an input to a calculation.
                            </p>
                          </li>
                        ))}
                      </ul>
                    </div>
                  ) : null}

                  <dl className="grid gap-x-6 gap-y-1 border-t border-line pt-2 text-meta sm:grid-cols-2">
                    <Meta term="Buyer liquidity">
                      {row.buyer_liquidity.cell ?? "—"} ·{" "}
                      <span
                        className={
                          row.buyer_liquidity.level === "DRY" ? "font-medium text-critical" : ""
                        }
                      >
                        {row.buyer_liquidity.level}
                      </span>
                      {row.buyer_liquidity.verified_buyers !== null
                        ? ` · ${row.buyer_liquidity.verified_buyers} verified`
                        : ""}
                    </Meta>
                    <Meta term="Contact eligibility">
                      {row.contact_eligibility.state === "DO_NOT_CONTACT" ? (
                        <span className="font-medium text-critical">
                          DO_NOT_CONTACT (absorbing)
                        </span>
                      ) : (
                        row.contact_eligibility.state
                      )}
                    </Meta>
                    <Meta term="Offer">
                      {row.offer.state}
                      {row.offer.reason_code ? (
                        <>
                          {" · "}
                          <code className="wos-mono text-critical">{row.offer.reason_code}</code>
                        </>
                      ) : null}
                    </Meta>
                    <Meta term="Estimated effort">{row.estimated_human_minutes} minutes</Meta>
                  </dl>

                  {blocked ? (
                    <div className="rounded-sm border border-critical/30 bg-critical-subtle p-2">
                      <p className="text-meta font-medium text-critical">
                        Blocked, and still listed
                      </p>
                      <ul className="mt-1 flex flex-wrap gap-1">
                        {row.gates.reason_codes.map((code) => (
                          <li key={code}>
                            <code className="wos-mono text-critical">{code}</code>
                          </li>
                        ))}
                      </ul>
                      {row.offer.detail ? (
                        <p className="mt-1 text-meta text-ink">{row.offer.detail}</p>
                      ) : null}
                    </div>
                  ) : null}

                  <p>
                    <Link
                      href={`/deals/${encodeURIComponent(row.deal_id)}`}
                      className="text-meta text-info underline"
                    >
                      Open the deal dossier
                    </Link>
                  </p>
                </div>
              </div>
            </article>
          );
        })}
      </div>

      <Panel title="Filters that do not exist" className="mt-6" tone="critical">
        <p className="max-w-prose text-ink">
          There is no filter, sort, or column based on a protected characteristic or a proxy for
          one: neighbourhood demographics, inferred vulnerability, names or language, household
          composition, health or disability, or an opaque vendor distress score.
        </p>
        <p className="mt-2 max-w-prose text-meta text-ink-secondary">
          They are absent from the interface, from the query string, and from the API's request
          schema. Adding one through a URL parameter does not work, because no such parameter is
          accepted.
        </p>
      </Panel>
    </>
  );
}

function Meta({ term, children }: { term: string; children: React.ReactNode }) {
  return (
    <div className="flex gap-2">
      <dt className="shrink-0 text-ink-secondary">{term}</dt>
      <dd className="min-w-0 text-ink">{children}</dd>
    </div>
  );
}
