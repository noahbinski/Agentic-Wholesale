import { getReasonCodes, getStatuses } from "@wholesale-os/api-client";
import { HashDisplay, Panel, SEVERITY_TONE, StatusBadge } from "@wholesale-os/ui";

import { PageHeader, UnavailableSurface } from "@/components/unavailable";
import { load, serverOptions } from "@/lib/api";

export const metadata = { title: "Reason codes — Agentic Wholesale" };

/**
 * The reason-code taxonomy, read from its canonical file.
 *
 * Nothing on this page is transcribed. The registry is parsed at runtime from
 * `shared/taxonomies/reason_codes.md` and cached by content hash, so editing the
 * taxonomy changes this page and no second list can drift from it.
 */
export default async function ReasonCodesPage() {
  const [codesResult, statusesResult] = await Promise.all([
    load(getReasonCodes(serverOptions())),
    load(getStatuses(serverOptions())),
  ]);

  if (!codesResult.ok) {
    return (
      <>
        <PageHeader title="Reason codes" />
        <UnavailableSurface
          surface="The reason-code taxonomy"
          result={codesResult}
          whatYouWouldSee="Every enumerated reason code, grouped by family."
        />
      </>
    );
  }

  const registry = codesResult.data;
  const statuses = statusesResult.ok ? statusesResult.data : null;

  return (
    <>
      <PageHeader
        title="Reason codes"
        description="Every block, hold, rejection, exclusion, and escalation carries one of these. A stage that stops without a code, or with a code not on this list, fails validation."
        badge={{ tone: "info", label: `${registry.count} codes` }}
      />

      <Panel title="Source" className="mb-6">
        <p className="flex flex-wrap items-center gap-3 text-meta">
          <code className="wos-mono text-ink">{registry.source_path}</code>
          <HashDisplay value={registry.content_sha256} label="content" length={16} />
          <span className="text-ink-secondary">{registry.families.length} families</span>
        </p>
        <p className="mt-2 max-w-prose text-ink-secondary">
          Parsed from the canonical file at request time. The application keeps no second copy, so
          this page and the engine cannot disagree about what a code means.
        </p>
      </Panel>

      {statuses ? (
        <Panel title="Deal states" className="mb-6">
          <div className="grid gap-4 lg:grid-cols-2">
            <div>
              <h3 className="text-meta font-semibold tracking-wide text-ink-secondary uppercase">
                Forward path
              </h3>
              <ol className="mt-1.5 flex flex-wrap gap-1">
                {statuses.forward_path.map((state) => (
                  <li key={state}>
                    <code className="wos-mono rounded-sm border border-line bg-surface-sunken px-1.5 py-0.5 text-ink">
                      {state}
                    </code>
                  </li>
                ))}
              </ol>
            </div>
            <div>
              <h3 className="text-meta font-semibold tracking-wide text-ink-secondary uppercase">
                Terminal and side states
              </h3>
              <ul className="mt-1.5 flex flex-wrap gap-1">
                {statuses.terminal_and_side.map((state) => (
                  <li key={state}>
                    <code
                      className={[
                        "wos-mono rounded-sm border px-1.5 py-0.5",
                        state === "DO_NOT_CONTACT"
                          ? "border-critical/25 bg-critical-subtle text-critical"
                          : "border-line bg-surface-sunken text-ink",
                      ].join(" ")}
                    >
                      {state}
                    </code>
                  </li>
                ))}
              </ul>
            </div>
          </div>
          <p className="mt-3 border-t border-line pt-3 text-meta text-ink-secondary">
            {statuses.note} Canonical enumeration:{" "}
            <code className="wos-mono">{statuses.canonical_enum_source}</code>
          </p>
        </Panel>
      ) : null}

      {registry.families.map((family) => {
        const codes = registry.codes.filter((code) => code.family === family);
        if (!codes.length) return null;
        const severity = SEVERITY_TONE[codes[0]?.severity ?? "SOFT"];
        return (
          <Panel
            key={family}
            title={
              <span className="flex flex-wrap items-center gap-2">
                <code className="wos-mono">{family}</code>
                {severity ? (
                  <StatusBadge tone={severity.tone} label={severity.label} size="sm" />
                ) : null}
              </span>
            }
            description={`${codes.length} code(s)`}
            className="mb-4"
          >
            <ul className="divide-y divide-line">
              {codes.map((code) => (
                <li key={code.code} className="flex flex-wrap gap-x-4 gap-y-1 py-2 first:pt-0 last:pb-0">
                  <code className="wos-mono w-full shrink-0 font-medium text-ink sm:w-96">
                    {code.code}
                  </code>
                  <p className="min-w-0 flex-1 text-ink-secondary">{code.meaning}</p>
                </li>
              ))}
            </ul>
          </Panel>
        );
      })}

      <Panel title="Usage rules" tone="critical">
        <ul className="max-w-prose list-disc space-y-1.5 pl-5 text-ink">
          <li>One primary code per stop; additional contributing codes go in a secondary list.</li>
          <li>Codes are stable identifiers. Renaming one is a breaking change.</li>
          <li>A code never carries free-text meaning; the detail belongs in the artifact.</li>
          <li>
            <code className="wos-mono">HUMAN_REVIEW.OPERATOR_OVERRIDE_RECORDED</code> applies to soft
            recommendations only. Hard gates have no override path, for any identity.
          </li>
        </ul>
      </Panel>
    </>
  );
}
