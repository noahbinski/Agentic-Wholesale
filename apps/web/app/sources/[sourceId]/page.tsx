import Link from "next/link";

import { getReasonCodes, getSource } from "@wholesale-os/api-client";
import {
  DefinitionRow,
  DoesNotExistNotice,
  Panel,
  ReasonPanel,
  StatusBadge,
  UnknownValue,
  sourceStatusTone,
} from "@wholesale-os/ui";

import { PageHeader, UnavailableSurface } from "@/components/unavailable";
import { load, serverOptions } from "@/lib/api";

/**
 * Source detail.
 *
 * The four questions the source gate keeps separate are kept separate here too:
 * can the Actor technically return data, do the terms permit access, may each
 * field be used or retained or contacted from, and is the data reliable enough.
 * Collapsing them is the error the architecture exists to prevent, so the page
 * shows a decision for each purpose plus separate contact and display verdicts.
 */
export default async function SourceDetailPage({
  params,
}: {
  params: Promise<{ sourceId: string }>;
}) {
  const { sourceId } = await params;
  const [detailResult, codesResult] = await Promise.all([
    load(getSource(sourceId, serverOptions())),
    load(getReasonCodes(serverOptions())),
  ]);

  if (!detailResult.ok) {
    return (
      <>
        <PageHeader title={sourceId} />
        <UnavailableSurface
          surface="Source detail"
          result={detailResult}
          whatYouWouldSee="This source's rights, purposes, Actor, tasks, and run history."
        />
      </>
    );
  }

  const detail = detailResult.data;
  const source = detail.source as Record<string, unknown>;
  const actor = detail.actor as Record<string, unknown>;
  const registry = Object.fromEntries(
    (codesResult.ok ? codesResult.data.codes : []).map((code) => [code.code, code]),
  );
  const tone = sourceStatusTone(detail.operational_status);

  return (
    <>
      <PageHeader
        title={String(source.source_id ?? sourceId)}
        description={
          <>
            {String(source.source_site ?? "unknown site")} ·{" "}
            <code className="wos-mono">{String(source.method ?? "—")}</code> · risk tier{" "}
            {String(source.risk_tier ?? "—")}
          </>
        }
        badge={{ tone: tone.tone, label: tone.label }}
        actions={
          <Link
            href="/sources"
            className="rounded-sm border border-line px-3 py-1.5 font-medium text-ink hover:bg-surface-sunken"
          >
            All sources
          </Link>
        }
      />

      <div className="mb-6 space-y-4">
        {detail.gate.by_purpose.map((decision) => (
          <ReasonPanel
            key={decision.purpose}
            title={`Authorization for ${decision.purpose}`}
            passed={decision.passed}
            reasonCodes={decision.reason_codes}
            detail={decision.detail}
            registry={registry}
            governingPath="_config/data_sources/registry.yaml"
            ownerRole="SOURCE_OWNER"
            evaluatedAt={detail.evaluated_at}
            rerunPermitted={false}
          />
        ))}
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Panel title="Rights and purpose">
          <dl>
            <DefinitionRow term="Authorization basis" mono>
              {String(source.authorization_or_risk_basis ?? "—")}
            </DefinitionRow>
            <DefinitionRow term="Approved purposes">
              <ValueList value={source.intended_purposes} emptyLabel="none declared" />
            </DefinitionRow>
            <DefinitionRow term="Prohibited uses">
              <ValueList value={source.prohibited_uses} emptyLabel="none recorded" critical />
            </DefinitionRow>
            <DefinitionRow term="Allowed fields">
              <ValueList
                value={source.allowed_fields}
                emptyLabel="none allowed — an empty allow-list permits no field"
              />
            </DefinitionRow>
            <DefinitionRow term="Dropped by default">
              <ValueList value={source.dropped_fields_default} emptyLabel="none" />
            </DefinitionRow>
            <DefinitionRow term="Geographies">
              <ValueList value={source.geographies} emptyLabel="none approved" />
            </DefinitionRow>
          </dl>
        </Panel>

        <Panel title="Contact, display, and retention">
          <dl>
            <DefinitionRow term="Contact use">
              <StatusBadge
                tone={detail.gate.contact_use.passed ? "success" : "critical"}
                label={detail.gate.contact_use.passed ? "Permitted" : "Not permitted"}
                size="sm"
                description="Being able to read a record is not permission to contact from it."
              />
              {detail.gate.contact_use.reason_codes.length ? (
                <ul className="mt-1 flex flex-wrap gap-1">
                  {detail.gate.contact_use.reason_codes.map((code) => (
                    <li key={code}>
                      <code className="wos-mono text-critical">{code}</code>
                    </li>
                  ))}
                </ul>
              ) : null}
            </DefinitionRow>
            <DefinitionRow term="Public display">
              <StatusBadge
                tone={detail.gate.public_display.passed ? "success" : "critical"}
                label={detail.gate.public_display.passed ? "Permitted" : "Not permitted"}
                size="sm"
              />
            </DefinitionRow>
            <DefinitionRow term="Display rights" mono>
              {String(source.display_rights ?? "—")}
            </DefinitionRow>
            <DefinitionRow term="Redistribution" mono>
              {String(source.redistribution_rights ?? "—")}
            </DefinitionRow>
            <DefinitionRow term="Raw retention">
              {String(source.raw_retention_days ?? "—")} days
            </DefinitionRow>
            <DefinitionRow term="Canonical retention" mono>
              {String(source.canonical_retention_rule ?? "—")}
            </DefinitionRow>
            <DefinitionRow term="Access-control boundary">
              <span className="text-ink">{String(source.access_control_boundary ?? "—")}</span>
            </DefinitionRow>
          </dl>
        </Panel>

        <Panel title="Actor">
          <dl>
            <DefinitionRow term="Actor ID" mono>
              {String(source.actor_id ?? "—")}
            </DefinitionRow>
            <DefinitionRow term="Canonical name" mono>
              {String(source.canonical_actor_name ?? "—") === "UNRESOLVED" ? (
                <span className="text-critical">UNRESOLVED</span>
              ) : (
                String(source.canonical_actor_name ?? "—")
              )}
            </DefinitionRow>
            <DefinitionRow term="Promotion status" mono>
              {String(actor.promotion_status ?? "—")}
            </DefinitionRow>
            <DefinitionRow term="Production enabled">
              <StatusBadge
                tone={actor.production_enabled ? "success" : "neutral"}
                label={actor.production_enabled ? "Yes" : "No"}
                size="sm"
              />
            </DefinitionRow>
            <DefinitionRow term="Adapter" mono>
              {String(source.adapter ?? "—")}
            </DefinitionRow>
            <DefinitionRow term="Schema snapshot" mono>
              {String(source.schema_snapshot ?? "") || (
                <span className="text-warning">not recorded</span>
              )}
            </DefinitionRow>
            <DefinitionRow term="Fallback" mono>
              {String(source.fallback_source_id ?? "—")}
            </DefinitionRow>
          </dl>
        </Panel>

        <Panel title="Approval and review">
          <dl>
            <DefinitionRow term="Approved by">
              {String(source.approved_by ?? "") || (
                <span className="text-critical">no approver recorded</span>
              )}
            </DefinitionRow>
            <DefinitionRow term="Terms review">
              {detail.terms_review.missing ? (
                <span className="text-critical">
                  not recorded — a blank review date blocks the source
                </span>
              ) : detail.terms_review.fresh ? (
                <span className="text-success">
                  current until {detail.terms_review.review_by} ({detail.terms_review.days_remaining}{" "}
                  days)
                </span>
              ) : (
                <span className="text-critical">expired {detail.terms_review.review_by}</span>
              )}
            </DefinitionRow>
            <DefinitionRow term="Terms URL" mono>
              {String(source.contract_or_terms_url ?? "") || "—"}
            </DefinitionRow>
            <DefinitionRow term="Connector owner">
              {String(source.connector_owner ?? "") || (
                <span className="text-warning">unassigned</span>
              )}
            </DefinitionRow>
          </dl>
        </Panel>
      </div>

      <Panel title="Promotion checklist" className="mt-6">
        <p className="mb-3 max-w-prose text-ink-secondary">
          A source stays disabled until every requirement below has recorded evidence and a human
          approval. There is no partial-promotion state.
        </p>
        <ul className="grid gap-1.5 sm:grid-cols-2">
          {detail.promotion_requirements.map((requirement) => (
            <li key={requirement} className="flex items-center gap-2">
              <StatusBadge tone="neutral" label="Not evidenced" size="sm" />
              <span className="wos-mono text-ink">{requirement}</span>
            </li>
          ))}
        </ul>
        <p className="mt-3 border-t border-line pt-3 text-meta text-ink-secondary">
          Evidence for these lives in canonical records that are not connected, so each shows as not
          evidenced rather than as satisfied.
        </p>
      </Panel>

      {detail.tasks.length ? (
        <Panel
          title="Approved task templates"
          description="Shown as data so you can see exactly what a run would submit. Not editable here."
          className="mt-6"
        >
          <ul className="space-y-3">
            {detail.tasks.map((task) => (
              <li key={task.template_id}>
                <div className="flex flex-wrap items-center gap-2">
                  <code className="wos-mono font-medium text-ink">{task.template_id}</code>
                  <StatusBadge tone="neutral" label="Immutable" size="sm" />
                  <code className="wos-mono text-ink-tertiary">{task.path}</code>
                </div>
                {task.parse_error ? (
                  <p className="mt-1 text-critical">{task.parse_error}</p>
                ) : (
                  <pre className="mt-1 max-h-56 overflow-auto rounded-sm border border-line bg-surface-sunken p-3 font-mono text-meta text-ink">
                    {JSON.stringify(task.content, null, 2)}
                  </pre>
                )}
              </li>
            ))}
          </ul>
        </Panel>
      ) : null}

      <div className="mt-6 grid gap-6 lg:grid-cols-2">
        <Panel title="Runs, spend, and quality">
          <dl>
            <DefinitionRow term="Last run">
              <UnknownValue reason={detail.operational_data_note} />
            </DefinitionRow>
            <DefinitionRow term="Verified snapshot">
              <UnknownValue reason={detail.operational_data_note} />
            </DefinitionRow>
            <DefinitionRow term="Spend against cap">
              <UnknownValue reason={detail.operational_data_note} />
            </DefinitionRow>
            <DefinitionRow term="Quarantined batches">
              <UnknownValue reason={detail.operational_data_note} />
            </DefinitionRow>
          </dl>
        </Panel>

        <Panel title="Controls that do not exist here">
          <div className="space-y-3">
            <DoesNotExistNotice
              what="A kill switch"
              why="Killing a source is a high-salience action requiring the source owner, re-authentication, a stated reason, and an append-only audit event. None of those can be recorded without an audit ledger, so the control is absent rather than rendered and refused."
            />
            <DoesNotExistNotice
              what="Quarantine release"
              why="Releasing a quarantined batch is a mutation requiring source-owner approval against an exact snapshot hash. It is not an ignore button, and it needs canonical state to exist at all."
            />
            <DoesNotExistNotice
              what="Block circumvention"
              why="Proxy rotation, CAPTCHA solving, and credential substitution have no representation in this interface at any permission level."
            />
          </div>
        </Panel>
      </div>
    </>
  );
}

function ValueList({
  value,
  emptyLabel,
  critical,
}: {
  value: unknown;
  emptyLabel: string;
  critical?: boolean;
}) {
  if (!Array.isArray(value) || value.length === 0) {
    return <span className="text-warning">{emptyLabel}</span>;
  }
  return (
    <ul className="flex flex-wrap gap-1">
      {value.map((entry, index) => (
        <li key={index}>
          <code
            className={[
              "wos-mono rounded-sm border px-1.5 py-0.5",
              critical
                ? "border-critical/25 bg-critical-subtle text-critical"
                : "border-line bg-surface-sunken text-ink-secondary",
            ].join(" ")}
          >
            {String(entry)}
          </code>
        </li>
      ))}
    </ul>
  );
}
