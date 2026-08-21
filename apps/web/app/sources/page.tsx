import Link from "next/link";

import { getReasonCodes, listSources } from "@wholesale-os/api-client";
import {
  DoesNotExistNotice,
  Panel,
  ReasonCodeBadge,
  ScrollableRegion,
  StatusBadge,
  UnknownValue,
  sourceStatusTone,
} from "@wholesale-os/ui";

import { PageHeader, UnavailableSurface } from "@/components/unavailable";
import { load, serverOptions } from "@/lib/api";

export const metadata = { title: "Source operations — Agentic Wholesale" };

/**
 * Source Operations Console — list.
 *
 * The operational status column is the *gate's* answer, not the registry's
 * `enabled` flag. A source can be enabled and still be blocked by an expired
 * terms review, and showing the flag instead of the decision would hide exactly
 * that case.
 */
export default async function SourcesPage() {
  const [sourcesResult, codesResult] = await Promise.all([
    load(listSources(serverOptions())),
    load(getReasonCodes(serverOptions())),
  ]);

  if (!sourcesResult.ok) {
    return (
      <>
        <PageHeader title="Source operations" />
        <UnavailableSurface
          surface="Source operations"
          result={sourcesResult}
          whatYouWouldSee="Source rights, purposes, promotion state, and run history."
        />
      </>
    );
  }

  const { sources, counts } = sourcesResult.data;
  const registry = Object.fromEntries(
    (codesResult.ok ? codesResult.data.codes : []).map((code) => [code.code, code]),
  );

  return (
    <>
      <PageHeader
        title="Source operations"
        description="Rights, purposes, and the authorization decision for each source. Technical accessibility is never permission."
        badge={{
          tone: counts.enabled > 0 ? "success" : "neutral",
          label: `${counts.enabled} of ${counts.total} enabled`,
        }}
      />

      <Panel className="mb-6 overflow-hidden" title="Registered sources">
        <ScrollableRegion label="Registered sources, scrollable horizontally" className="-mx-4">
          <table className="w-full min-w-[64rem] border-collapse text-table">
            <caption className="wos-sr-only">
              One row per registered source, with its risk tier, gate decision, rights, and review
              status.
            </caption>
            <thead>
              <tr className="border-b border-line text-left text-meta text-ink-secondary">
                <th scope="col" className="px-4 py-2 font-medium">Source</th>
                <th scope="col" className="px-4 py-2 font-medium">Status</th>
                <th scope="col" className="px-4 py-2 font-medium">Tier</th>
                <th scope="col" className="px-4 py-2 font-medium">Purposes</th>
                <th scope="col" className="px-4 py-2 font-medium">Terms review</th>
                <th scope="col" className="px-4 py-2 font-medium">Contact use</th>
                <th scope="col" className="px-4 py-2 font-medium">Last run</th>
                <th scope="col" className="px-4 py-2 font-medium">Spend</th>
                <th scope="col" className="px-4 py-2 font-medium">Blocking reasons</th>
              </tr>
            </thead>
            <tbody>
              {sources.map((source) => {
                const tone = sourceStatusTone(source.operational_status);
                return (
                  <tr key={source.source_id} className="border-b border-line align-top last:border-b-0">
                    <td className="px-4 py-3">
                      <Link
                        href={`/sources/${encodeURIComponent(source.source_id)}`}
                        className="wos-mono font-medium text-info underline"
                      >
                        {source.source_id}
                      </Link>
                      <p className="mt-0.5 text-meta text-ink-secondary">{source.source_site}</p>
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge tone={tone.tone} label={tone.label} size="sm" />
                    </td>
                    <td className="px-4 py-3">
                      <span className={source.risk_tier === "D" ? "font-medium text-critical" : ""}>
                        {source.risk_tier}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      {source.approved_purposes.length ? (
                        <ul className="space-y-0.5">
                          {source.approved_purposes.map((purpose) => (
                            <li key={purpose} className="text-meta text-ink-secondary">
                              {purpose}
                            </li>
                          ))}
                        </ul>
                      ) : (
                        <span className="text-warning">none declared</span>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      {source.terms_review.missing ? (
                        <span className="text-critical">not recorded</span>
                      ) : source.terms_review.fresh ? (
                        <span className="text-success">
                          {source.terms_review.days_remaining} days
                        </span>
                      ) : (
                        <span className="text-critical">expired</span>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      {source.contact_outreach_use_allowed ? (
                        <span className="text-success">permitted</span>
                      ) : (
                        <span className="text-ink-secondary">not permitted</span>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      <UnknownValue reason="Run history is canonical operational state, which is not connected." />
                    </td>
                    <td className="px-4 py-3">
                      <UnknownValue reason="Spend is recorded against runs in canonical state." />
                    </td>
                    <td className="px-4 py-3">
                      <ul className="flex flex-wrap gap-1">
                        {source.blocking_reason_codes.map((code) => (
                          <li key={code}>
                            <ReasonCodeBadge code={code} registry={registry} />
                          </li>
                        ))}
                      </ul>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </ScrollableRegion>
      </Panel>

      <div className="grid gap-6 lg:grid-cols-2">
        <Panel title="Starting a run">
          <p className="max-w-prose text-ink">
            A run intent names an approved source, an approved task template, and an approved
            purpose. The Actor input is materialised server-side from that template and the target
            market configuration.
          </p>
          <p className="mt-3 max-w-prose text-ink-secondary">
            No source currently passes its gate, and production runs additionally require a durable
            workflow runtime for idempotency and unknown-outcome reconciliation. No run control is
            rendered.
          </p>
          <div className="mt-4">
            <DoesNotExistNotice
              what="An arbitrary Actor runner"
              why="There is no form that accepts an Actor ID, an input document, a URL, a field list, or a cap above policy. The concept has no route, no endpoint, and no request schema."
            />
          </div>
        </Panel>

        <Panel title="What is not shown, and why">
          <ul className="space-y-3">
            <li>
              <p className="font-medium text-ink">Run history and quarantine</p>
              <p className="text-meta text-ink-secondary">
                Canonical operational state is not connected. These are unknown, not empty.
              </p>
            </li>
            <li>
              <p className="font-medium text-ink">Access-control circumvention</p>
              <p className="text-meta text-ink-secondary">
                CAPTCHA solving, proxy rotation, and credential substitution do not appear anywhere
                in this interface. Encountering a block is a stop, recorded as{" "}
                <code className="wos-mono">SOURCE_RIGHTS.ACCESS_CONTROL_ENCOUNTERED</code>.
              </p>
            </li>
            <li>
              <p className="font-medium text-ink">Cap increases</p>
              <p className="text-meta text-ink-secondary">
                Raising a cost ceiling is an approval-matrix action against canonical configuration,
                not a field on a run form.
              </p>
            </li>
          </ul>
        </Panel>
      </div>
    </>
  );
}
