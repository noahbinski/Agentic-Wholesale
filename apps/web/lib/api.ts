/**
 * Server-side API access for React Server Components.
 *
 * Server components talk to the application API over an absolute URL; the
 * browser talks to it through the same-origin rewrite in `next.config.mjs`. Both
 * go through the same generated client, so there is one request contract.
 */
import {
  ApiProblem,
  ApiUnreachable,
  type Envelope,
  type RequestOptions,
} from "@wholesale-os/api-client";

const API_ORIGIN = process.env.APPLICATION_API_URL ?? "http://127.0.0.1:8000";

/** Base options for a call made from a server component. */
export function serverOptions(extra: RequestOptions = {}): RequestOptions {
  return { baseUrl: `${API_ORIGIN}/api/v1`, ...extra };
}

export interface Loaded<T> {
  ok: true;
  envelope: Envelope<T>;
  data: T;
}

export interface Failed {
  ok: false;
  problem: ApiProblem | null;
  unreachable: boolean;
  message: string;
}

export type Result<T> = Loaded<T> | Failed;

/**
 * Await a client call and turn its refusal into a value rather than an exception.
 *
 * A 503 for a missing adapter is an expected, renderable outcome on most of
 * these screens - it is the honest content of the page, not an error boundary
 * case. Letting it throw would replace a precise explanation with a generic one.
 */
export async function load<T>(promise: Promise<Envelope<T>>): Promise<Result<T>> {
  try {
    const envelope = await promise;
    return { ok: true, envelope, data: envelope.data };
  } catch (error) {
    if (error instanceof ApiProblem) {
      return { ok: false, problem: error, unreachable: false, message: error.body.detail };
    }
    if (error instanceof ApiUnreachable) {
      return {
        ok: false,
        problem: null,
        unreachable: true,
        message:
          "The application API is not reachable. Start it with `make api-dev`, or check APPLICATION_API_URL.",
      };
    }
    return {
      ok: false,
      problem: null,
      unreachable: false,
      message: error instanceof Error ? error.message : "Unexpected failure loading this view.",
    };
  }
}

/** Convenience for the many screens that only need the payload or nothing. */
export function dataOrNull<T>(result: Result<T>): T | null {
  return result.ok ? result.data : null;
}
