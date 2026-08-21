import Link from "next/link";

import { getMarketConfiguration, getMarketReadiness } from "@wholesale-os/api-client";
import { DefinitionRow, HashDisplay, Panel, StatusBadge, VersionPill } from "@wholesale-os/ui";

import { PageHeader, UnavailableSurface } from "@/components/unavailable";
import { load, serverOptions } from "@/lib/api";

export const metadata = { title: "Market console — Agentic Wholesale" };

/**
 * Market and Compliance Console — overview.
 *
 * Renders the configuration as recorded, with its provenance. Every value here
 * is read from `_config/market/target_market.yaml` through the engine's own
 * loader, so this page and a running stage cannot disagree about what the
 * configuration says.
 */
export default async function MarketPage() {
  const [readinessResult, configResult] = await Promise.all([
    load(getMarketReadiness(serverOptions())),
    load(getMarketConfiguration(serverOptions())),
  ]);

  if (!readinessResult.ok) {
    return (
      <>
        <PageHeader title="Market console" />
        <UnavailableSurface
          surface="Market console"
          result={readinessResult}
          whatYouWouldSee="Activation status, the configuration, and every dependency."
        />
      </>
    );
  }

  const readiness = readinessResult.data;
  const config = configResult.ok ? configResult.data : null;
  const content = (config?.content ?? {}) as Record<string, Record<string, unknown>>;

  return (
    <>
      <PageHeader
        title="Market console"
        description="One market, its configuration, and the evidence that would let it operate."
        badge={{
          tone: readiness.market.status === "APPROVED" ? "success" : "critical",
          label: readiness.market.status ?? "UNCONFIGURED",
        }}
        actions={
          <Link
            href="/market/readiness"
            className="rounded-sm border border-line px-3 py-1.5 font-medium text-ink hover:bg-surface-sunken"
          >
            Readiness checklist
          </Link>
        }
      />

      <Panel title="Header" className="mb-6" tone={readiness.gate.passed ? "success" : "critical"}>
        <dl>
          <DefinitionRow term="Status">
            <StatusBadge
              tone={readiness.market.status === "APPROVED" ? "success" : "critical"}
              label={readiness.market.status ?? "UNCONFIGURED"}
              description={
                readiness.market.status === "APPROVED"
                  ? "Activated."
                  : "Not activated. Every stage from 01 onward checks this first."
              }
            />
          </DefinitionRow>
          <DefinitionRow term="Configuration">
            <VersionPill
              path={readiness.market.canonical_path}
              version={readiness.market.configuration_version}
              hash={readiness.market.configuration_sha256}
              status={config?.status}
              attention={config?.status !== "APPROVED"}
            />
          </DefinitionRow>
          <DefinitionRow term="Activation ID">
            <span className="text-ink-tertiary">
              None. No activation record has been created.
            </span>
          </DefinitionRow>
          <DefinitionRow term="Approving identities">
            <span className="text-ink-tertiary">
              Principal and compliance approvals are both outstanding.
            </span>
          </DefinitionRow>
          <DefinitionRow term="Blockers">
            <span className="font-medium text-critical">
              {readiness.checklist.blocker_count} unresolved
            </span>{" "}
            of {readiness.checklist.total_count} checks
          </DefinitionRow>
          <DefinitionRow term="Last evaluated" mono>
            {readiness.evaluated_at}
          </DefinitionRow>
        </dl>
      </Panel>

      <div className="grid gap-6 lg:grid-cols-2">
        <ConfigSection
          title="Market scope"
          path="/market"
          fields={content.market}
          keys={[
            "country",
            "state_code",
            "state_name",
            "metro_name",
            "counties",
            "cities",
            "zip_codes",
            "excluded_areas",
            "timezone",
          ]}
          note="An empty footprint includes nothing. Exclusions are evaluated before inclusions."
        />

        <ConfigSection
          title="Operator posture"
          path="/operator_posture"
          fields={content.operator_posture}
          keys={[
            "acts_as_principal_buyer",
            "real_estate_license_status",
            "wholesaler_registration_required",
            "wholesaler_registration_status",
            "approved_remote_operation",
          ]}
          note="A null requirement is unresolved, and unresolved is a block."
        />

        <ConfigSection
          title="Operating strategy"
          path="/strategy"
          fields={content.strategy}
          keys={[
            "acquisition_lane",
            "primary_exit",
            "fallback_exit",
            "buyer_archetypes",
            "target_contract_price_min",
            "target_contract_price_max",
            "target_arv_min",
            "target_arv_max",
            "target_assignment_fee_min",
            "maximum_earnest_money",
            "maximum_days_to_close",
          ]}
          note="The primary exit must be confirmed in writing by the closing partner."
        />

        <ConfigSection
          title="Underwriting"
          path="/underwriting"
          fields={content.underwriting}
          keys={[
            "market_regime",
            "market_regime_evidence",
            "market_regime_approved_by",
            "comp_sale_window_months",
            "comp_radius_miles_default",
            "minimum_comp_count",
            "sold_record_verification_standard",
            "repair_estimate_method",
          ]}
          note="A null market regime blocks the offer rule rather than defaulting to a baseline."
        />

        <ConfigSection
          title="Legal and closing"
          path="/legal_and_closing"
          fields={content.legal_and_closing}
          keys={[
            "counsel_required_before_activation",
            "title_or_closing_partner_required",
            "assignment_supported",
            "double_close_supported",
            "required_disclosures",
            "unresolved_questions",
          ]}
          note="Applicability is determined by counsel. Unresolved is never assumed inapplicable."
        />

        <ConfigSection
          title="Outreach posture"
          path="/outreach"
          fields={content.outreach}
          keys={[
            "pilot_channels",
            "prohibited_channels",
            "ai_voice_allowed",
            "automated_cold_sms_allowed",
            "human_approval_required_for_first_contact",
            "national_dnc_process_required",
          ]}
          note="Prohibited channels are policy, not a preference, and are not offered as toggles."
        />
      </div>

      <Panel title="History" className="mt-6">
        <p className="text-ink-secondary">
          Prior configurations and activations are canonical records. With no database connected,
          none can be listed.
        </p>
        <p className="mt-2 text-meta text-ink-secondary">
          When connected, a configuration change never overwrites its predecessor: it produces a new
          version and a new hash, and the prior version stays readable with the reason it was
          superseded.
        </p>
      </Panel>
    </>
  );
}

function ConfigSection({
  title,
  path,
  fields,
  keys,
  note,
}: {
  title: string;
  path: string;
  fields: Record<string, unknown> | undefined;
  keys: string[];
  note: string;
}) {
  return (
    <Panel title={title} description={<code className="wos-mono">{path}</code>}>
      <dl>
        {keys.map((key) => (
          <DefinitionRow key={key} term={key.replaceAll("_", " ")}>
            <ConfigValue value={fields?.[key]} />
          </DefinitionRow>
        ))}
      </dl>
      <p className="mt-3 border-t border-line pt-3 text-meta text-ink-secondary">{note}</p>
    </Panel>
  );
}

/**
 * Renders a configuration value, distinguishing the three kinds of "nothing".
 *
 * Null, empty string, and empty list are different states with different
 * meanings, and the operating system treats all three as blocks rather than as
 * permission — so the display names each one instead of showing a shared dash.
 */
function ConfigValue({ value }: { value: unknown }) {
  if (value === null || value === undefined) {
    return <span className="text-warning">unresolved (null)</span>;
  }
  if (value === "") {
    return <span className="text-warning">unresolved (blank)</span>;
  }
  if (Array.isArray(value)) {
    if (value.length === 0) return <span className="text-warning">empty list</span>;
    return (
      <span className="flex flex-wrap gap-1">
        {value.map((entry, index) => (
          <code
            key={index}
            className="wos-mono rounded-sm border border-line bg-surface-sunken px-1.5 py-0.5"
          >
            {String(entry)}
          </code>
        ))}
      </span>
    );
  }
  if (typeof value === "boolean") {
    return <span className={value ? "text-success" : "text-ink"}>{String(value)}</span>;
  }
  return <span className="wos-mono">{String(value)}</span>;
}
