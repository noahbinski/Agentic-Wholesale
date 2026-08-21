import Link from "next/link";

import { listLeads } from "@wholesale-os/api-client";
import { Panel, StatusBadge, dealStatusTone } from "@wholesale-os/ui";

import { PageHeader, UnavailableSurface } from "@/components/unavailable";
import { load, serverOptions } from "@/lib/api";

export const metadata = { title: "Deals — Agentic Wholesale" };

export default async function DealsPage() {
  const result = await load(listLeads(serverOptions()));

  if (!result.ok) {
    return (
      <>
        <PageHeader title="Deals" />
        <UnavailableSurface
          surface="Deals"
          result={result}
          whatYouWouldSee="Every deal with its canonical state, current stage, blockers, and next permitted action."
        />
      </>
    );
  }

  const rows = result.data.rows;

  return (
    <>
      <PageHeader
        title="Deals"
        description={result.data.note}
        badge={{ tone: "synthetic", label: "Synthetic" }}
      />

      <Panel title="Deals">
        <ul className="divide-y divide-line">
          {rows.map((row) => (
            <li key={row.deal_id} className="flex flex-wrap items-center gap-3 py-3 first:pt-0 last:pb-0">
              <StatusBadge tone={dealStatusTone(row.deal_status)} label={row.deal_status} size="sm" />
              <div className="min-w-0 flex-1">
                <Link
                  href={`/deals/${encodeURIComponent(row.deal_id)}`}
                  className="font-medium text-info underline"
                >
                  {row.address}
                </Link>
                <p className="mt-0.5 flex flex-wrap gap-x-3 text-meta text-ink-secondary">
                  <code className="wos-mono">{row.deal_id}</code>
                  <span>stage {row.stage}</span>
                  {row.gates.reason_codes.length ? (
                    <span className="text-critical">{row.gates.reason_codes[0]}</span>
                  ) : null}
                </p>
              </div>
            </li>
          ))}
        </ul>
      </Panel>
    </>
  );
}
