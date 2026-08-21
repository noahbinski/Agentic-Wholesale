import type { Envelope } from "@wholesale-os/api-client";
import { Panel } from "@wholesale-os/ui";

import { PageHeader, UnavailableSurface } from "@/components/unavailable";
import { load } from "@/lib/api";

/**
 * A surface whose data lives in canonical state that is not connected.
 *
 * These pages exist rather than 404ing, for a specific reason: an operator needs
 * to be able to find out what the system *would* do here and what it is missing.
 * A missing route teaches nothing; a route that renders an empty table lies.
 *
 * The page always attempts the real call. Whatever the API refuses with — a
 * missing adapter, a policy block, an unsupported operation — is what gets
 * rendered, in the API's own words.
 */
export async function GatedSurface({
  title,
  description,
  surfaceContract,
  whatYouWouldSee,
  loader,
  notes,
}: {
  title: string;
  description: string;
  /** Surface number in app/SURFACES.md, where one applies. */
  surfaceContract?: string;
  whatYouWouldSee: string;
  loader: () => Promise<Envelope<unknown>>;
  notes?: { heading: string; body: React.ReactNode }[];
}) {
  const result = await load(loader());

  return (
    <>
      <PageHeader title={title} description={description} />

      {result.ok ? (
        <Panel title="Response">
          <pre className="max-h-[32rem] overflow-auto font-mono text-meta text-ink">
            {JSON.stringify(result.data, null, 2)}
          </pre>
        </Panel>
      ) : (
        <UnavailableSurface surface={title} result={result} whatYouWouldSee={whatYouWouldSee} />
      )}

      {surfaceContract ? (
        <Panel title="Surface contract" className="mt-6">
          <p className="max-w-prose text-ink">{surfaceContract}</p>
          <p className="mt-2 text-meta text-ink-secondary">
            From <code className="wos-mono">app/SURFACES.md</code>, which remains authoritative for
            what this screen must show, must never allow, and how it fails.
          </p>
        </Panel>
      ) : null}

      {notes?.map((note) => (
        <Panel key={note.heading} title={note.heading} className="mt-6">
          <div className="max-w-prose text-ink">{note.body}</div>
        </Panel>
      ))}
    </>
  );
}
