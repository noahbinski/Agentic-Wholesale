/**
 * The single path from the browser to the application API.
 *
 * Nothing else in the web app calls `fetch`. Centralising it is what makes the
 * following guarantees checkable rather than aspirational:
 *
 * - a problem response becomes a typed `ApiProblem`, never a thrown string;
 * - capability failures are distinguishable from policy blocks at the call site;
 * - `no-store` is honoured for sensitive routes;
 * - no credential, PII, or identifier is ever placed in a query string by this
 *   layer.
 */

export const DEFAULT_BASE_URL = "/api/v1";

/** Mirrors the API's problem taxonomy. Each maps to a different operator action. */
export type ProblemKind =
  | "validation"
  | "malformed-request"
  | "unauthenticated"
  | "permission"
  | "not-found"
  | "policy-block"
  | "state-conflict"
  | "stale-version"
  | "rate-limit"
  | "capability-unavailable"
  | "unsupported"
  | "provider-unknown-outcome"
  | "internal-defect"
  | "engine-unavailable";

export interface Resolution {
  kind: string;
  owner_role?: string | null;
  required_evidence?: string[];
  runbook?: string | null;
  detail?: string | null;
}

export interface ProblemBody {
  type: string;
  title: string;
  status: number;
  detail: string;
  instance?: string | null;
  request_id?: string | null;
  reason_codes: string[];
  resolution: Resolution[];
  versions: Record<string, unknown>;
  retryable: boolean;
  required_capability?: string | null;
  capability_state?: string | null;
}

export interface ResponseMeta {
  request_id: string;
  served_at: string;
  runtime_mode: "DEMO" | "LOCAL_CONNECTED" | "PRODUCTION";
  capabilities: string[];
  versions: {
    app: string;
    api: string;
    engine: string;
    git_commit?: string | null;
    market_configuration_sha256?: string | null;
    workspace_root?: string | null;
  };
  synthetic: boolean;
}

export interface Envelope<T> {
  data: T;
  meta: ResponseMeta;
  warnings: string[];
  reason_codes: string[];
}

/**
 * A failure the API described in its own vocabulary.
 *
 * Carries enough to render the exact reason panel the surface contracts require:
 * the codes, what would resolve them, and who owns that resolution.
 */
export class ApiProblem extends Error {
  readonly body: ProblemBody;

  constructor(body: ProblemBody) {
    super(body.detail || body.title);
    this.name = "ApiProblem";
    this.body = body;
  }

  get kind(): ProblemKind {
    const tail = this.body.type.split(":").pop();
    return (tail ?? "internal-defect") as ProblemKind;
  }

  get status(): number {
    return this.body.status;
  }

  get reasonCodes(): string[] {
    return this.body.reason_codes ?? [];
  }

  /** A missing adapter. The remedy is installation work, not a policy decision. */
  get isCapabilityUnavailable(): boolean {
    return this.kind === "capability-unavailable";
  }

  /** A deterministic gate said no. There is a reason code and an owner. */
  get isPolicyBlock(): boolean {
    return this.kind === "policy-block";
  }

  /** The capability does not exist. No override is coming. */
  get isUnsupported(): boolean {
    return this.kind === "unsupported";
  }

  get isStale(): boolean {
    return this.kind === "stale-version";
  }
}

/** Thrown when the API could not be reached at all - distinct from any refusal. */
export class ApiUnreachable extends Error {
  constructor(readonly cause: unknown) {
    super(
      "The application API could not be reached. This is a connectivity failure, not a policy decision.",
    );
    this.name = "ApiUnreachable";
  }
}

export interface RequestOptions {
  method?: "GET" | "POST" | "PATCH" | "PUT" | "DELETE";
  body?: unknown;
  /** Concurrency token for draft and review artifacts. */
  ifMatch?: string;
  /** Required on retryable or externally consequential mutations. */
  idempotencyKey?: string;
  signal?: AbortSignal;
  baseUrl?: string;
  /** Server components pass an absolute base URL; the browser uses the proxy path. */
  headers?: Record<string, string>;
}

function isProblemBody(value: unknown): value is ProblemBody {
  return (
    typeof value === "object" &&
    value !== null &&
    typeof (value as ProblemBody).type === "string" &&
    typeof (value as ProblemBody).status === "number"
  );
}

export async function request<T>(path: string, options: RequestOptions = {}): Promise<Envelope<T>> {
  const base = options.baseUrl ?? DEFAULT_BASE_URL;
  const url = `${base}${path}`;

  const headers: Record<string, string> = {
    Accept: "application/json",
    ...options.headers,
  };
  if (options.body !== undefined) headers["Content-Type"] = "application/json";
  if (options.ifMatch) headers["If-Match"] = options.ifMatch;
  if (options.idempotencyKey) headers["Idempotency-Key"] = options.idempotencyKey;

  let response: Response;
  try {
    response = await fetch(url, {
      method: options.method ?? "GET",
      headers,
      body: options.body === undefined ? undefined : JSON.stringify(options.body),
      signal: options.signal,
      // Operational state is never served from a cache. A stale approval or a
      // stale eligibility decision is worse than a slow one.
      cache: "no-store",
      credentials: "same-origin",
    });
  } catch (cause) {
    throw new ApiUnreachable(cause);
  }

  const text = await response.text();
  let parsed: unknown = null;
  if (text) {
    try {
      parsed = JSON.parse(text);
    } catch {
      parsed = null;
    }
  }

  if (!response.ok) {
    if (isProblemBody(parsed)) throw new ApiProblem(parsed);
    throw new ApiProblem({
      type: "urn:agentic-wholesale:problem:internal-defect",
      title: "Unexpected response",
      status: response.status,
      detail: `The API returned ${response.status} without a problem document.`,
      reason_codes: [],
      resolution: [],
      versions: {},
      retryable: false,
    });
  }

  return parsed as Envelope<T>;
}

export function get<T>(path: string, options: RequestOptions = {}): Promise<Envelope<T>> {
  return request<T>(path, { ...options, method: "GET" });
}

export function post<T>(path: string, body?: unknown, options: RequestOptions = {}): Promise<Envelope<T>> {
  return request<T>(path, { ...options, method: "POST", body });
}

export function patch<T>(path: string, body: unknown, options: RequestOptions = {}): Promise<Envelope<T>> {
  return request<T>(path, { ...options, method: "PATCH", body });
}
