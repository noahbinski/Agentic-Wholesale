import Link from "next/link";

import { getMarketReadiness, getReasonCodes } from "@wholesale-os/api-client";
import {
  DefinitionRow,
  HashDisplay,
  Panel,
  ReasonPanel,
  StatusBadge,
  checklistTone,
} from "@wholesale-os/ui";

import { PageHeader, UnavailableSurface } from "@/components/unavailable";
import { load, serverOptions } from "@/lib/api";

export const metadata = { title: "Market readiness — Agentic Wholesale" };

/**
 * Market and Compliance Console — readiness.
 *
 * The gate verdict is the engine's, unmodified. The checklist arranges its
 * reasons into the groups the surface contract names and attaches an owner and an
 * evidence pointer to each.
 *
 * Unresolved items are rendered as blocks, not as blanks. A null in a canonical
 * file is a question nobody has answered; showing it as an empty cell invites an
 * operator to read it as "fine".
 */
export default async function MarketReadinessPage() {
  const [readinessResult, codesResult] = await Promise.all([
    load(getMarketReadiness(serverOptions())),
    load(getReasonCodes(serverOptions())),
  ]);

  if (!readinessResult.ok) {
    return (
      <>
        <PageHeader title="Market readiness" />
        <UnavailableSurface
          surface="Market readiness"
          result={readinessResult}
          whatYouWouldSee="Every activation dependency, its evidence, and its owner."
        />
      </>
    );
  }

  const readiness = readinessResult.data;
  const registry = Object.fromEntries(
    (codesResult.ok ? codesResult.data.codes : []).map((code) => [code.code, code]),
  );

  const byGroup = readiness.checklist.groups.map((group) => ({
    group,
    items: readiness.checklist.items.filter((item) => item.group === group),
  }));

  return (
    <>
      <PageHeader
        title="Market readiness"
        description={
          <>
            {readiness.market.metro_name ?? readiness.market.state_code ?? "No market configured"} ·
            configuration v{readiness.market.configuration_version ?? "—"}
          </>
        }
        badge={{
          tone: readiness.gate.passed ? "success" : "critical",
          label: readiness.market.status ?? "UNCONFIGURED",
        }}
      />

      <div className="mb-6 grid gap-4 lg:grid-cols-[2fr_1fr]">
        <ReasonPanel
          title="Market activation gate"
          passed={readiness.gate.passed}
          reasonCodes={[...new Set(readiness.gate.reason_codes)]}
          detail={readiness.gate.detail}
          registry={registry}
          governingPath={readiness.market.canonical_path}
          governingVersion={readiness.market.configuration_version}
          ownerRole="PRINCIPAL_OPERATOR and LEGAL_COMPLIANCE_OWNER"
          evaluatedAt={readiness.gate.checked_at}
          rerunPermitted={false}
          unknownCodes={readiness.gate.unknown_reason_codes}
        />

        <Panel title="Configuration">
          <dl>
            <DefinitionRow term="Canonical path" mono>
              {readiness.market.canonical_path}
            </DefinitionRow>
            <DefinitionRow term="Version">
              {readiness.market.configuration_version ?? "unversioned"}
            </DefinitionRow>
            <DefinitionRow term="Content hash">
              <HashDisplay value={readiness.market.configuration_sha256} length={16} />
            </DefinitionRow>
            <DefinitionRow term="Timezone">{readiness.market.timezone || "—"}</DefinitionRow>
            <DefinitionRow term="Lane">{readiness.market.acquisition_lane ?? "—"}</DefinitionRow>
            <DefinitionRow term="Primary exit">{readiness.market.primary_exit ?? "—"}</DefinitionRow>
          </dl>
          <p className="mt-3 border-t border-line pt-3 text-meta text-ink-secondary">
            The hash covers parsed content, not bytes. Reformatting the file does not invalidate an
            activation; changing a value does.
          </p>
          <p className="mt-2">
            <Link href="/strategy" className="text-meta text-info underline">
              Open the Strategy Studio
            </Link>
          </p>
        </Panel>
      </div>

      <Panel
        title="Readiness checklist"
        description={`${readiness.checklist.satisfied_count} of ${readiness.checklist.total_count} satisfied · ${readiness.checklist.blocker_count} unresolved`}
        className="mb-6"
      >
        <div className="space-y-6">
          {byGroup.map(({ group, items }) =>
            items.length ? (
              <section key={group}>
                <h3 className="text-meta font-semibold tracking-wide text-ink-secondary uppercase">
                  {group}
                </h3>
                <ul className="mt-2 divide-y divide-line">
                  {items.map((item) => {
                    const tone = checklistTone(item.state);
                    return (
                      <li key={item.item_id} className="flex flex-wrap gap-3 py-2.5">
                        <div className="w-24 shrink-0">
                          <StatusBadge tone={tone.tone} label={tone.label} size="sm" />
                        </div>
                        <div className="min-w-0 flex-1">
                          <p className="text-ink">{item.label}</p>
                          <p className="mt-0.5 max-w-prose text-meta text-ink-secondary">
                            {item.detail}
                          </p>
                          <p className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-meta text-ink-tertiary">
                            <span>Owner: {item.owner_role}</span>
                            {item.evidence_path ? (
                              <span className="wos-mono">
                                {item.evidence_path}
                                {item.evidence_pointer ?? ""}
                              </span>
                            ) : (
                              <span>Evidence lives outside the configuration file.</span>
                            )}
                            {item.reason_codes.map((code) => (
                              <code key={code} className="wos-mono text-critical">
                                {code}
                              </code>
                            ))}
                          </p>
                        </div>
                      </li>
                    );
                  })}
                </ul>
              </section>
            ) : null,
          )}
        </div>
      </Panel>

      <Panel title="Activation" tone="critical">
        <dl>
          <DefinitionRow term="Request state">{readiness.activation.state}</DefinitionRow>
          <DefinitionRow term="Required capability" mono>
            {readiness.activation.capability}
          </DefinitionRow>
          <DefinitionRow term="Required approvals">
            <ul className="space-y-1">
              {readiness.activation.required_approvals.map((approval) => (
                <li key={approval.role} className="flex items-center gap-2">
                  <StatusBadge tone="neutral" label={approval.state.replaceAll("_", " ")} size="sm" />
                  <span>{approval.role}</span>
                </li>
              ))}
            </ul>
          </DefinitionRow>
        </dl>

        <p className="mt-3 max-w-prose border-t border-line pt-3 text-ink">
          {readiness.activation.note}
        </p>

        <p className="mt-3 text-meta text-ink-secondary">
          No control is rendered to activate this market. Two distinct identities must approve an
          exact configuration hash through the approval service, and that service requires a durable
          workflow runtime this installation does not have. A disabled button here would suggest
          those requirements are a permission away.
        </p>
      </Panel>
    </>
  );
}
