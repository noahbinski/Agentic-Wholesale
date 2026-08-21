import { listConnections } from "@wholesale-os/api-client";
import { DefinitionRow, Panel, StatusBadge, connectorTone } from "@wholesale-os/ui";

import { PageHeader, UnavailableSurface } from "@/components/unavailable";
import { load, serverOptions } from "@/lib/api";

export const metadata = { title: "Integrations — Agentic Wholesale" };

type SecretTone = { tone: "success" | "neutral" | "critical" | "warning"; label: string };

const SECRET_TONE: Record<string, SecretTone> = {
  CONFIGURED: { tone: "success", label: "Configured" },
  NOT_SET: { tone: "neutral", label: "Not set" },
  INVALID: { tone: "critical", label: "Invalid" },
  EXPIRING: { tone: "warning", label: "Expiring" },
  REVOKED: { tone: "critical", label: "Revoked" },
};

/** A state this build does not recognise is reported as such, not guessed at. */
const UNKNOWN_SECRET_TONE: SecretTone = { tone: "neutral", label: "Unrecognised state" };

/**
 * Connectors and credentials.
 *
 * Credentials are shown by name and status, never by value. There is no reveal
 * control anywhere on this page, because the application does not hold a value
 * it could reveal — the default backend reads the deployment's environment.
 */
export default async function IntegrationsPage() {
  const result = await load(listConnections(serverOptions()));

  if (!result.ok) {
    return (
      <>
        <PageHeader title="Integrations" />
        <UnavailableSurface
          surface="Integrations"
          result={result}
          whatYouWouldSee="Each connector, its credential status, and a non-mutating connection test."
        />
      </>
    );
  }

  const { connectors, note } = result.data;

  return (
    <>
      <PageHeader
        title="Integrations"
        description="Connectors, credential status, and connection tests. A test authenticates a credential; it starts nothing and sends nothing."
      />

      <div className="mb-6 rounded-sm border border-line bg-surface-sunken px-4 py-3 text-ink-secondary">
        {note}
      </div>

      <div className="space-y-4">
        {connectors.map((connector) => {
          const tone = connectorTone(connector.state);
          return (
            <Panel
              key={connector.connector_id}
              title={
                <span className="flex flex-wrap items-center gap-2">
                  {connector.display_name}
                  <StatusBadge tone={tone.tone} label={tone.label} size="sm" />
                </span>
              }
              description={connector.purpose}
            >
              {connector.notes ? (
                <p className="mb-3 max-w-prose text-ink">{connector.notes}</p>
              ) : null}

              <dl>
                <DefinitionRow term="Grants capability">
                  {connector.capabilities.length ? (
                    <span className="flex flex-wrap gap-1.5">
                      {connector.capabilities.map((capability) => (
                        <code
                          key={capability}
                          className="wos-mono rounded-sm border border-line bg-surface-sunken px-1.5 py-0.5"
                        >
                          {capability}
                        </code>
                      ))}
                    </span>
                  ) : (
                    <span className="text-ink-tertiary">
                      None directly. It supports other capabilities.
                    </span>
                  )}
                </DefinitionRow>

                {Object.entries(connector.non_secret_settings).length ? (
                  <DefinitionRow term="Settings" mono>
                    <ul className="space-y-0.5">
                      {Object.entries(connector.non_secret_settings).map(([key, value]) => (
                        <li key={key}>
                          {key}: {value === null || value === undefined ? "—" : String(value)}
                        </li>
                      ))}
                    </ul>
                  </DefinitionRow>
                ) : null}

                <DefinitionRow term="Documentation" mono>
                  {connector.documentation}
                </DefinitionRow>

                <DefinitionRow term="Connection test">
                  {connector.testable ? (
                    connector.last_test ? (
                      <span>
                        {String((connector.last_test as Record<string, unknown>).detail ?? "")}
                      </span>
                    ) : (
                      <span className="text-ink-secondary">
                        Not run. A test performs one authenticated read and nothing else.
                      </span>
                    )
                  ) : (
                    <span className="text-ink-secondary">
                      No non-mutating test exists for this connector. Its state is derived from
                      configured settings and startup readiness.
                    </span>
                  )}
                </DefinitionRow>
              </dl>

              {connector.secrets.length ? (
                <div className="mt-4 border-t border-line pt-3">
                  <h3 className="text-meta font-semibold tracking-wide text-ink-secondary uppercase">
                    Credentials
                  </h3>
                  <ul className="mt-2 space-y-2">
                    {connector.secrets.map((secret) => {
                      const secretTone = SECRET_TONE[secret.state] ?? UNKNOWN_SECRET_TONE;
                      return (
                        <li
                          key={secret.ref_id}
                          className="rounded-sm border border-line bg-surface-sunken px-3 py-2"
                        >
                          <div className="flex flex-wrap items-center gap-2">
                            <code className="wos-mono text-ink">{secret.env_var ?? secret.ref_id}</code>
                            <StatusBadge tone={secretTone.tone} label={secretTone.label} size="sm" />
                            {secret.restart_required_after_change ? (
                              <span className="text-meta text-ink-tertiary">
                                restart required after change
                              </span>
                            ) : null}
                          </div>
                          {secret.note ? (
                            <p className="mt-1 max-w-prose text-meta text-ink-secondary">
                              {secret.note}
                            </p>
                          ) : null}
                          <p className="mt-1 text-meta text-ink-tertiary">
                            Backend: {secret.backend}
                            {secret.writable_from_ui
                              ? " · writable from this screen"
                              : " · read-only from this screen"}
                            {secret.last_validated_at ? ` · validated ${secret.last_validated_at}` : ""}
                          </p>
                        </li>
                      );
                    })}
                  </ul>
                </div>
              ) : null}
            </Panel>
          );
        })}
      </div>

      <Panel title="Why there is no reveal control" className="mt-6">
        <p className="max-w-prose text-ink">
          The default secret backend reads variable names from the deployment environment. The
          application never holds the value, so there is nothing for a reveal control to show. When
          a writable backend is enabled, a stored secret is still write-only: it is accepted once
          and never returned.
        </p>
      </Panel>
    </>
  );
}
