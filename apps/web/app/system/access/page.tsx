import { getRoles, getSystemStatus } from "@wholesale-os/api-client";
import { HashDisplay, Panel, ScrollableRegion, StatusBadge } from "@wholesale-os/ui";

import { PageHeader, UnavailableSurface } from "@/components/unavailable";
import { load, serverOptions } from "@/lib/api";

export const metadata = { title: "Access — Agentic Wholesale" };

const GRANT_STYLE: Record<string, string> = {
  APPROVE: "bg-action-subtle text-action font-semibold",
  EXECUTE: "bg-info-subtle text-info font-medium",
  READ: "text-ink-secondary",
  NONE: "text-ink-tertiary",
};

const GRANT_GLYPH: Record<string, string> = {
  APPROVE: "A",
  EXECUTE: "X",
  READ: "R",
  NONE: "—",
};

/**
 * Roles, the permission matrix, and separation-of-duties pairs.
 *
 * Role names are the repository's, verbatim. There is no ADMIN row, because no
 * bypass role exists — a role that could approve everything would defeat every
 * separation pair below it.
 */
export default async function AccessPage() {
  const [rolesResult, statusResult] = await Promise.all([
    load(getRoles(serverOptions())),
    load(getSystemStatus(serverOptions())),
  ]);

  if (!rolesResult.ok) {
    return (
      <>
        <PageHeader title="Access" />
        <UnavailableSurface
          surface="Access"
          result={rolesResult}
          whatYouWouldSee="Roles, the permission matrix, and separation-of-duties pairs."
        />
      </>
    );
  }

  const registry = rolesResult.data;
  const status = statusResult.ok ? statusResult.data : null;
  const roleIds = registry.roles.map((role) => role.role_id);

  return (
    <>
      <PageHeader
        title="Access"
        description="Roles compose with organization, market, and deal scopes. A role grants nothing outside its scopes, and a new role starts with no permissions."
      />

      {status ? (
        <Panel title="Current principal" className="mb-6" tone="warning">
          <dl className="grid gap-x-6 gap-y-1 sm:grid-cols-2">
            <Row term="Subject">{status.principal.display_name}</Row>
            <Row term="Actor kind">
              <StatusBadge
                tone={status.principal.actor_kind === "HUMAN" ? "success" : "warning"}
                label={status.principal.actor_kind}
                size="sm"
              />
            </Row>
            <Row term="Assurance">{status.principal.assurance}</Row>
            <Row term="Roles">{status.principal.roles.join(", ") || "none"}</Row>
          </dl>
          {status.principal.warning ? (
            <p className="mt-3 border-t border-line pt-3 text-warning">
              {status.principal.warning}
            </p>
          ) : null}
          <p className="mt-2 text-meta text-ink-secondary">
            Holding several roles does not let one identity satisfy both halves of a
            separation-of-duties pair. The check is on identity, not on role count.
          </p>
        </Panel>
      ) : null}

      <Panel title="Roles" className="mb-6">
        <ul className="divide-y divide-line">
          {registry.roles.map((role) => (
            <li key={role.role_id} className="flex flex-wrap gap-x-4 gap-y-1 py-2.5 first:pt-0 last:pb-0">
              <code className="wos-mono w-full shrink-0 font-medium text-ink sm:w-72">
                {role.role_id}
              </code>
              <p className="min-w-0 flex-1 text-ink-secondary">{role.owns}</p>
            </li>
          ))}
        </ul>
      </Panel>

      <Panel title="Permission matrix" className="mb-6">
        <ScrollableRegion label="Permission matrix, scrollable horizontally" className="-mx-4">
          <table className="w-full min-w-[72rem] border-collapse text-table">
            <caption className="wos-sr-only">
              Rows are actions, columns are roles. A means approve, X means execute, R means read,
              and an em dash means no access.
            </caption>
            <thead>
              <tr className="border-b border-line text-meta text-ink-secondary">
                <th scope="col" className="sticky left-0 bg-surface px-4 py-2 text-left font-medium">
                  Action
                </th>
                {roleIds.map((roleId) => (
                  <th key={roleId} scope="col" className="px-2 py-2 text-center font-medium">
                    <span className="block max-w-20 truncate" title={roleId}>
                      {roleId.replace(/^(EXTERNAL|ACQUISITIONS|READ_ONLY)_/, "")}
                    </span>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {registry.matrix.map((row) => (
                <tr key={row.action} className="border-b border-line last:border-b-0">
                  <th scope="row" className="sticky left-0 bg-surface px-4 py-1.5 text-left font-normal text-ink">
                    {row.action}
                  </th>
                  {roleIds.map((roleId) => {
                    const grant = row.grants[roleId] ?? "NONE";
                    return (
                      <td key={roleId} className={`px-2 py-1.5 text-center ${GRANT_STYLE[grant]}`}>
                        <span aria-hidden="true">{GRANT_GLYPH[grant]}</span>
                        <span className="wos-sr-only">{grant.toLowerCase()}</span>
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </ScrollableRegion>
        <p className="mt-3 border-t border-line pt-3 text-meta text-ink-secondary">
          A = approve · X = execute · R = read · — = no access. Read from{" "}
          <code className="wos-mono">{registry.source_path}</code>{" "}
          <HashDisplay value={registry.content_sha256} length={10} />
        </p>
      </Panel>

      <div className="grid gap-6 lg:grid-cols-2">
        <Panel title="Separation of duties" tone="critical">
          <ul className="space-y-2">
            {registry.separation_of_duties.map((pair) => (
              <li key={pair} className="flex gap-2">
                <span aria-hidden="true" className="text-critical">
                  ⇄
                </span>
                <span className="text-ink">{pair}</span>
              </li>
            ))}
          </ul>
          <p className="mt-3 max-w-prose border-t border-line pt-3 text-meta text-ink-secondary">
            Enforced, not advisory. A solo operator holding several roles still needs a second
            identity, or a documented and logged compensating control, for each pair. The system
            does not silently permit self-approval because there is only one person.
          </p>
        </Panel>

        <Panel title="What the orchestrator may never hold" tone="critical">
          <ul className="flex flex-wrap gap-1.5">
            {registry.never_held_by_model.map((authority) => (
              <li key={authority}>
                <code className="wos-mono rounded-sm border border-critical/25 bg-critical-subtle px-1.5 py-0.5 text-critical">
                  {authority}
                </code>
              </li>
            ))}
          </ul>
          <p className="mt-3 max-w-prose text-meta text-ink-secondary">
            The orchestrator has no standing role. It receives, per stage invocation, the tool set
            in the allowlist and nothing else, and a sub-task receives a strict subset of its
            parent's rights.
          </p>
        </Panel>
      </div>
    </>
  );
}

function Row({ term, children }: { term: string; children: React.ReactNode }) {
  return (
    <div className="flex gap-2">
      <dt className="shrink-0 text-meta text-ink-secondary">{term}</dt>
      <dd className="min-w-0 text-ink">{children}</dd>
    </div>
  );
}
