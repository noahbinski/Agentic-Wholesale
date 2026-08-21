import { getConfigCatalog, listDrafts } from "@wholesale-os/api-client";
import { PROTECTED_DISPLAY_ONLY } from "@wholesale-os/config-ui-metadata";
import {
  ArtifactDiffViewer,
  HashDisplay,
  Panel,
  StatusBadge,
  VersionPill,
} from "@wholesale-os/ui";

import { DraftActions } from "@/components/strategy/draft-actions";
import { PageHeader, UnavailableSurface } from "@/components/unavailable";
import { load, serverOptions } from "@/lib/api";

export const metadata = { title: "Strategy studio — Agentic Wholesale" };

type DraftTone = { tone: "info" | "warning" | "success" | "neutral"; label: string };

const DRAFT_TONE: Record<string, DraftTone> = {
  DRAFT: { tone: "info", label: "Draft" },
  IN_REVIEW: { tone: "warning", label: "In review" },
  PROMOTED: { tone: "success", label: "Promoted" },
  WITHDRAWN: { tone: "neutral", label: "Withdrawn" },
  ARCHIVED: { tone: "neutral", label: "Archived" },
};

const UNKNOWN_DRAFT_TONE: DraftTone = { tone: "neutral", label: "Unrecognised state" };

/**
 * Strategy and Configuration Studio.
 *
 * The shipped configuration is blank and DRAFT on purpose: this project does not
 * ship a market or a strategy that anyone has approved. Editing happens in an
 * isolated draft, and the canonical file is untouched until a validated,
 * reviewed draft is promoted by someone other than its author.
 */
export default async function StrategyPage() {
  const [catalogResult, draftsResult] = await Promise.all([
    load(getConfigCatalog(serverOptions())),
    load(listDrafts(undefined, serverOptions())),
  ]);

  if (!catalogResult.ok) {
    return (
      <>
        <PageHeader title="Strategy studio" />
        <UnavailableSurface
          surface="Strategy studio"
          result={catalogResult}
          whatYouWouldSee="Every registered configuration file, its version, and its draft state."
        />
      </>
    );
  }

  const { entries, note } = catalogResult.data;
  const drafts = draftsResult.ok ? draftsResult.data.drafts : [];
  const activeDrafts = drafts.filter((d) => d.state === "DRAFT" || d.state === "IN_REVIEW");

  const sections = [...new Set(entries.map((e) => e.studio_section ?? "other"))];

  return (
    <>
      <PageHeader
        title="Strategy studio"
        description="Author your own market and operating policy. Nothing here ships pre-approved, and nothing takes effect until it is validated, reviewed, and promoted."
        badge={{
          tone: activeDrafts.length ? "info" : "neutral",
          label: `${activeDrafts.length} active draft(s)`,
        }}
      />

      <div className="mb-6 rounded-sm border border-line bg-surface-sunken px-4 py-3 text-ink-secondary">
        {note}
      </div>

      {activeDrafts.length ? (
        <Panel title="Active drafts" className="mb-6">
          <ul className="divide-y divide-line">
            {activeDrafts.map((draft) => {
              const tone = DRAFT_TONE[draft.state] ?? UNKNOWN_DRAFT_TONE;
              const validation = draft.validation;
              return (
                <li key={draft.draft_id} className="py-4 first:pt-0 last:pb-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <code className="wos-mono font-medium text-ink">{draft.config_key}</code>
                    <StatusBadge tone={tone.tone} label={tone.label} size="sm" />
                    <StatusBadge
                      tone="neutral"
                      label="Non-canonical"
                      size="sm"
                      description={draft.canonical_note}
                    />
                  </div>

                  <dl className="mt-2 grid gap-x-6 gap-y-1 text-meta sm:grid-cols-2">
                    <Meta term="Draft">{draft.draft_id}</Meta>
                    <Meta term="Owner">{draft.owner}</Meta>
                    <Meta term="Base">
                      <HashDisplay value={draft.base_sha256} length={10} />
                    </Meta>
                    <Meta term="Proposed">
                      <HashDisplay value={draft.proposed_sha256} length={10} />
                    </Meta>
                    <Meta term="Updated">{draft.updated_at}</Meta>
                    <Meta term="Lock">
                      {draft.lock
                        ? `${draft.lock.owner} until ${draft.lock.expires_at}`
                        : "not held"}
                    </Meta>
                  </dl>

                  {validation ? (
                    <div className="mt-3">
                      <div className="flex flex-wrap items-center gap-2">
                        <StatusBadge
                          tone={validation.valid ? "success" : "critical"}
                          label={validation.valid ? "Validates" : "Does not validate"}
                          size="sm"
                        />
                        <span className="text-meta text-ink-secondary">
                          {validation.schema_errors.length} schema error(s),{" "}
                          {validation.semantic_errors.length} semantic error(s)
                        </span>
                      </div>

                      {validation.semantic_errors.length ? (
                        <ul className="mt-2 space-y-1.5">
                          {validation.semantic_errors.map((error) => (
                            <li key={error.path} className="flex flex-wrap gap-2">
                              <code className="wos-mono shrink-0 text-critical">{error.path}</code>
                              <span className="min-w-0 flex-1 text-ink">{error.message}</span>
                              {error.reason_code ? (
                                <code className="wos-mono text-critical">{error.reason_code}</code>
                              ) : null}
                            </li>
                          ))}
                        </ul>
                      ) : null}

                      {validation.schema_errors.length ? (
                        <ul className="mt-2 space-y-1.5">
                          {validation.schema_errors.slice(0, 8).map((error, index) => (
                            <li key={index} className="flex flex-wrap gap-2">
                              <code className="wos-mono shrink-0 text-critical">{error.path}</code>
                              <span className="min-w-0 flex-1 text-ink">{error.message}</span>
                            </li>
                          ))}
                        </ul>
                      ) : null}
                    </div>
                  ) : (
                    <p className="mt-2 text-meta text-ink-secondary">
                      Not yet validated. Client-side checks are for immediate feedback only; the
                      server's verdict is the one that counts.
                    </p>
                  )}

                  <div className="mt-3">
                    <DraftActions
                      configKey={draft.config_key}
                      editable
                      draftId={draft.draft_id}
                      draftState={draft.state}
                      validated={Boolean(validation?.valid)}
                    />
                  </div>
                </li>
              );
            })}
          </ul>
        </Panel>
      ) : null}

      {sections.map((section) => {
        const sectionEntries = entries.filter((e) => (e.studio_section ?? "other") === section);
        if (!sectionEntries.length) return null;
        return (
          <Panel
            key={section}
            title={section.charAt(0).toUpperCase() + section.slice(1)}
            className="mb-6"
          >
            <ul className="divide-y divide-line">
              {sectionEntries.map((entry) => {
                const entryDrafts = drafts.filter(
                  (d) => d.config_key === entry.config_key && (d.state === "DRAFT" || d.state === "IN_REVIEW"),
                );
                return (
                  <li key={entry.config_key} className="py-4 first:pt-0 last:pb-0">
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div className="min-w-0">
                        <div className="flex flex-wrap items-center gap-2">
                          <h3 className="text-body font-medium text-ink">{entry.title}</h3>
                          {entry.activation_dependency ? (
                            <StatusBadge
                              tone="warning"
                              label="Activation dependency"
                              size="sm"
                              description="A change here invalidates the recorded activation hash."
                            />
                          ) : null}
                          {!entry.editable ? (
                            <StatusBadge
                              tone="critical"
                              label="Protected"
                              size="sm"
                              description="Legal text and field maps change through counsel review."
                            />
                          ) : null}
                        </div>
                        <p className="mt-0.5 max-w-prose text-meta text-ink-secondary">
                          {entry.summary}
                        </p>
                        <div className="mt-2 flex flex-wrap items-center gap-2">
                          <VersionPill
                            path={entry.canonical_path}
                            version={entry.version}
                            hash={entry.content_sha256}
                            status={entry.status}
                            attention={entry.status === "DRAFT"}
                          />
                        </div>
                        <p className="mt-1.5 flex flex-wrap gap-x-4 gap-y-1 text-meta text-ink-tertiary">
                          <span>Owner: {entry.owner_role}</span>
                          <span>Approval: {entry.approval_class.replaceAll("_", " ").toLowerCase()}</span>
                          {entry.schema_path ? (
                            <span className="wos-mono">{entry.schema_path}</span>
                          ) : (
                            <span>No JSON Schema registered</span>
                          )}
                        </p>
                        {entry.parse_error ? (
                          <p className="mt-1 text-critical">{entry.parse_error}</p>
                        ) : null}
                      </div>

                      <div className="shrink-0">
                        {entryDrafts.length ? (
                          <p className="text-meta text-ink-secondary">
                            {entryDrafts.length} draft(s) open above
                          </p>
                        ) : (
                          <DraftActions configKey={entry.config_key} editable={entry.editable} />
                        )}
                      </div>
                    </div>
                  </li>
                );
              })}
            </ul>
          </Panel>
        );
      })}

      <Panel
        title="Protected behaviour"
        description="Displayed with its source and rationale, never offered as a toggle."
        tone="critical"
      >
        <ul className="grid gap-3 sm:grid-cols-2">
          {PROTECTED_DISPLAY_ONLY.map((item) => (
            <li key={item.label} className="rounded-sm border border-line bg-surface-sunken p-3">
              <p className="text-body font-medium text-ink">{item.label}</p>
              <p className="mt-1 text-meta text-ink-secondary">{item.rationale}</p>
              <code className="mt-1 block wos-mono text-ink-tertiary">{item.source_path}</code>
            </li>
          ))}
        </ul>
      </Panel>

      <Panel title="How promotion works" className="mt-6">
        <ol className="max-w-prose list-decimal space-y-1.5 pl-5 text-ink">
          <li>Edit in an isolated draft; the canonical file is never written during editing.</li>
          <li>Server-side schema and semantic validation decide, not the browser.</li>
          <li>A diff is computed by canonical path, and the impact on activation is stated.</li>
          <li>The version's final numeric segment increments; the proposed hash is computed.</li>
          <li>Review binds to that exact hash. Any further edit invalidates it.</li>
          <li>
            Promotion re-reads the canonical file, refuses if its hash moved, writes a temporary
            file, re-parses and re-validates <em>that file</em>, then atomically replaces the
            original.
          </li>
          <li>
            If any post-write check fails, the exact prior bytes are restored. A half-promoted
            policy file is a value nobody chose.
          </li>
          <li>Nothing is ever pushed to a remote repository.</li>
        </ol>

        <div className="mt-4">
          <ArtifactDiffViewer
            entries={[]}
            impactNote="A diff appears here once a draft differs from its canonical base."
          />
        </div>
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
