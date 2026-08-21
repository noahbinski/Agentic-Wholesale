import Link from "next/link";

import { getDeal } from "@wholesale-os/api-client";
import {
  FactKindBadge,
  Panel,
  ProvenanceLink,
  RangeValue,
  SourceConflictPanel,
  StatusBadge,
  dealStatusTone,
} from "@wholesale-os/ui";

import { PageHeader, UnavailableSurface } from "@/components/unavailable";
import { load, serverOptions } from "@/lib/api";

/** A value the fixture reports as an established range. */
interface RangeLike {
  fact_kind: "ESTIMATE";
  low: string;
  base: string;
  high: string;
  confidence: string;
  basis: string;
}

/** A value the fixture reports as not established, with the reason it is not. */
interface UnknownLike {
  fact_kind: "UNKNOWN";
  reason: string;
}

type MaybeRange = RangeLike | UnknownLike;

/**
 * Renders a range, or the reason there is not one.
 *
 * An unknown value never falls back to a blank or a zero: the two read as
 * "nothing to see" when the truth is "this has not been established".
 */
function MaybeRangeValue({ value }: { value: MaybeRange }) {
  if (value.fact_kind === "UNKNOWN") {
    return <RangeValue unknownReason={value.reason} />;
  }
  return (
    <RangeValue
      low={value.low}
      base={value.base}
      high={value.high}
      unit="USD"
      confidence={value.confidence}
      basis={value.basis}
    />
  );
}

/** The twelve tabs the surface contract names, in order. */
const TABS = [
  { id: "property", label: "Property and listing timeline" },
  { id: "ownership", label: "Ownership and authority" },
  { id: "comps", label: "Comps and map" },
  { id: "repairs", label: "Repairs and condition" },
  { id: "underwriting", label: "Underwriting scenarios" },
  { id: "conversations", label: "Conversations and commitments" },
  { id: "compliance", label: "Compliance and disclosures" },
  { id: "offers-contracts", label: "Offers and contracts" },
  { id: "title", label: "Title and diligence" },
  { id: "buyers", label: "Buyers and disposition" },
  { id: "closing", label: "Closing and financials" },
  { id: "trace", label: "Provenance and audit" },
] as const;

/** Stages 02 through 18, from the workflow this dossier renders. */
const STAGES = [
  "02 normalize and resolve",
  "03 enrichment",
  "04 signal extraction",
  "05 preliminary underwriting",
  "06 deal and liquidity score",
  "07 contact eligibility",
  "08 outreach planning",
  "09 conversation intake",
  "10 seller and property verification",
  "11 final underwriting",
  "12 offer approval and delivery",
  "13 contract intake",
  "14 diligence and title",
  "15 buyer matching",
  "16 disposition",
  "17 closing",
  "18 reconciliation and postmortem",
];

/**
 * Deal Dossier.
 *
 * The stage rail is navigation, not a way to jump states: clicking a stage opens
 * what that stage produced, and nothing here advances a deal. Tabs that have no
 * data show their exact stage or capability state rather than an invented
 * placeholder.
 */
export default async function DealPage({ params }: { params: Promise<{ dealId: string }> }) {
  const { dealId } = await params;
  const result = await load(getDeal(dealId, serverOptions()));

  if (!result.ok) {
    return (
      <>
        <PageHeader title={dealId} />
        <UnavailableSurface
          surface="The deal dossier"
          result={result}
          whatYouWouldSee="Twelve tabs of canonical records with provenance on every derived value."
        />
      </>
    );
  }

  const payload = result.data as Record<string, unknown>;
  const header = payload.header as Record<string, unknown> | undefined;
  const row = payload.row as Record<string, unknown> | undefined;
  const available = (payload.tabs_available as string[] | undefined) ?? [];
  const unavailable = (payload.tabs_unavailable as string[] | undefined) ?? [];
  const unavailableReason = String(payload.tabs_unavailable_reason ?? "");
  const status = String(header?.status ?? "UNKNOWN");
  const currentStage = String(header?.stage ?? "");

  return (
    <>
      <PageHeader
        title={String(header?.address ?? dealId)}
        description={
          <span className="flex flex-wrap gap-x-3">
            <code className="wos-mono">{String(header?.deal_id ?? dealId)}</code>
            <code className="wos-mono">{String(header?.property_id ?? "")}</code>
            <span>stage {currentStage}</span>
          </span>
        }
        badge={{ tone: dealStatusTone(status), label: status }}
        actions={
          <Link
            href="/deals"
            className="rounded-sm border border-line px-3 py-1.5 font-medium text-ink hover:bg-surface-sunken"
          >
            All deals
          </Link>
        }
      />

      <Panel title="Header" className="mb-6" tone={dealStatusTone(status)}>
        <dl className="grid gap-x-8 gap-y-2 sm:grid-cols-2">
          <Row term="Current state">
            <StatusBadge tone={dealStatusTone(status)} label={status} size="sm" />
          </Row>
          <Row term="Stage">{currentStage}</Row>
          <Row term="Workflow">
            <span className="text-ink-tertiary">
              No durable runtime. No operation is running for this deal.
            </span>
          </Row>
          <Row term="Next permitted action">{String(header?.next_permitted_action ?? "—")}</Row>
        </dl>

        {Array.isArray(header?.blockers) && header.blockers.length ? (
          <div className="mt-3 border-t border-line pt-3">
            <p className="text-meta font-medium tracking-wide text-ink-secondary uppercase">
              Blockers
            </p>
            <ul className="mt-1 flex flex-wrap gap-1.5">
              {(header.blockers as string[]).map((code) => (
                <li key={code}>
                  <code className="wos-mono rounded-sm border border-critical/25 bg-critical-subtle px-1.5 py-0.5 text-critical">
                    {code}
                  </code>
                </li>
              ))}
            </ul>
          </div>
        ) : null}
      </Panel>

      <Panel title="Stage rail" description="Navigation only. Nothing here advances a deal." className="mb-6">
        <ol className="flex flex-wrap gap-1.5">
          {STAGES.map((stage) => {
            const reached = currentStage && stage.startsWith(currentStage.slice(0, 2));
            const past =
              currentStage && Number(stage.slice(0, 2)) < Number(currentStage.slice(0, 2));
            return (
              <li key={stage}>
                <span
                  className={[
                    "inline-flex rounded-sm border px-2 py-0.5 text-meta",
                    reached
                      ? "border-action/30 bg-action-subtle font-medium text-action"
                      : past
                        ? "border-success/25 bg-success-subtle text-success"
                        : "border-line bg-surface-sunken text-ink-tertiary",
                  ].join(" ")}
                  aria-current={reached ? "step" : undefined}
                >
                  {stage}
                  <span className="wos-sr-only">
                    {reached ? " — current" : past ? " — completed" : " — not reached"}
                  </span>
                </span>
              </li>
            );
          })}
        </ol>
      </Panel>

      <Panel title="Tabs" className="mb-6">
        <ul className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
          {TABS.map((tab) => {
            const isAvailable = available.includes(tab.id);
            return (
              <li
                key={tab.id}
                className="flex items-center justify-between gap-2 rounded-sm border border-line px-3 py-2"
              >
                <span className={isAvailable ? "text-ink" : "text-ink-tertiary"}>{tab.label}</span>
                <StatusBadge
                  tone={isAvailable ? "info" : "neutral"}
                  label={isAvailable ? "Has data" : "No data"}
                  size="sm"
                  description={isAvailable ? undefined : unavailableReason}
                />
              </li>
            );
          })}
        </ul>
        {unavailable.length ? (
          <p className="mt-3 max-w-prose border-t border-line pt-3 text-meta text-ink-secondary">
            {unavailableReason}
          </p>
        ) : null}
      </Panel>

      {row ? (
        <div className="grid gap-6 lg:grid-cols-2">
          <Panel
            title="Property and listing timeline"
            description="Per-source assertions, preserved."
          >
            <SourceConflictPanel
              assertions={row.sources as never}
              conflict={row.conflict as never}
            />
          </Panel>

          <Panel title="Underwriting scenarios">
            <div className="space-y-4">
              <div>
                <p className="flex items-center gap-1.5 text-meta font-medium tracking-wide text-ink-secondary uppercase">
                  ARV
                  <ProvenanceLink
                    field="ARV"
                    unavailableReason="Trace composition requires the audit ledger, which is not connected."
                  />
                </p>
                <div className="mt-1">
                  <MaybeRangeValue value={row.arv as MaybeRange} />
                </div>
              </div>

              <div>
                <p className="flex items-center gap-1.5 text-meta font-medium tracking-wide text-ink-secondary uppercase">
                  Repairs
                  <ProvenanceLink
                    field="repair estimate"
                    unavailableReason="Trace composition requires the audit ledger, which is not connected."
                  />
                </p>
                <div className="mt-1">
                  <MaybeRangeValue value={row.repairs as MaybeRange} />
                </div>
              </div>

              <div className="border-t border-line pt-3">
                <p className="text-meta font-medium tracking-wide text-ink-secondary uppercase">
                  Score
                </p>
                {row.score ? (
                  <p className="wos-mono text-section font-semibold text-ink">
                    {(row.score as { value: number }).value}
                  </p>
                ) : (
                  <>
                    <p className="text-body font-medium text-ink-tertiary">No score</p>
                    <p className="max-w-prose text-meta text-ink-secondary">
                      {String(row.score_absent_reason ?? "")}
                    </p>
                  </>
                )}
              </div>
            </div>
          </Panel>

          <Panel title="Signals" description="Facts and hypotheses, never in the same list.">
            <div className="space-y-3">
              {(row.signals as { facts: { value: string; evidence_tier: string }[] }).facts.map(
                (fact, index) => (
                  <div key={index} className="flex flex-wrap items-center gap-2">
                    <FactKindBadge kind="FACT" />
                    <span className="text-ink">{fact.value}</span>
                    <span className="text-meta text-ink-tertiary">{fact.evidence_tier}</span>
                  </div>
                ),
              )}
              {(row.signals as { hypotheses: { value: string; basis: string }[] }).hypotheses.map(
                (hypothesis, index) => (
                  <div
                    key={index}
                    className="rounded-sm border border-dashed border-warning/40 bg-warning-subtle p-2"
                  >
                    <div className="flex flex-wrap items-center gap-2">
                      <FactKindBadge kind="HYPOTHESIS" />
                      <span className="text-ink italic">{hypothesis.value}</span>
                    </div>
                    <p className="mt-0.5 text-meta text-ink-secondary">
                      {hypothesis.basis} It is not, and cannot become, an input to a calculation.
                    </p>
                  </div>
                ),
              )}
            </div>
          </Panel>

          <Panel title="Compliance and disclosures">
            <dl className="space-y-2">
              <Row term="Contact eligibility">
                {String((row.contact_eligibility as { state: string }).state)}
              </Row>
              <Row term="Expiry">
                {String((row.contact_eligibility as { expires_at: string | null }).expires_at ?? "—")}
              </Row>
            </dl>
            {(row.contact_eligibility as { absorbing?: boolean }).absorbing ? (
              <p className="mt-3 rounded-sm border border-critical/30 bg-critical-subtle p-2 text-critical">
                {String((row.contact_eligibility as { detail?: string }).detail ?? "")}
              </p>
            ) : null}
            <p className="mt-3 border-t border-line pt-3 text-meta text-ink-secondary">
              No opt-out control is rendered. Recording a suppression requires a durable runtime and
              an audit ledger; a control that appeared to work while recording nothing would be
              worse than none.
            </p>
          </Panel>
        </div>
      ) : null}

      <Panel title="Version behaviour" className="mt-6">
        <p className="max-w-prose text-ink">
          No tab edits a historical artifact in place. A correction creates a new artifact and a new
          version, and the two are visibly linked by what supersedes what.
        </p>
      </Panel>
    </>
  );
}

function Row({ term, children }: { term: string; children: React.ReactNode }) {
  return (
    <div className="flex flex-wrap items-baseline gap-2">
      <dt className="w-40 shrink-0 text-meta text-ink-secondary">{term}</dt>
      <dd className="min-w-0 flex-1 text-ink">{children}</dd>
    </div>
  );
}
