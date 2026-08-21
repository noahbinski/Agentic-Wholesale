/**
 * Endpoint functions for the application API.
 *
 * One function per operation, thin by design. Any logic that appears here is a
 * decision the browser is making, which is exactly what the architecture puts
 * server-side - so these functions do nothing but name a path and a type.
 */
import { type Envelope, type RequestOptions, get, patch, post } from "./http";
import type {
  CapabilitiesPayload,
  ConfigCatalog,
  ConfigDiff,
  ConfigEntryState,
  ConnectionList,
  DoctorResult,
  Draft,
  DraftValidation,
  LeadInbox,
  MarketReadiness,
  ReasonCodeRegistry,
  RoleRegistry,
  SetupChecklist,
  SourceDetail,
  SourceList,
  StatusRegistry,
  SystemStatus,
  Versions,
} from "./views";

export * from "./http";
export * from "./views";
export type { paths as ApiPaths } from "./generated/schema";

// --- System -----------------------------------------------------------------

export const getSystemStatus = (o?: RequestOptions) => get<SystemStatus>("/system/status", o);
export const getCapabilities = (o?: RequestOptions) => get<CapabilitiesPayload>("/system/capabilities", o);
export const getVersions = (o?: RequestOptions) => get<Versions>("/system/versions", o);
export const runDoctor = (o?: RequestOptions) => post<DoctorResult>("/system/doctor", undefined, o);
export const getAccess = (o?: RequestOptions) => get<RoleRegistry & Record<string, unknown>>("/system/access", o);

// --- Setup ------------------------------------------------------------------

export const getSetupChecklist = (o?: RequestOptions) => get<SetupChecklist>("/setup/checklist", o);

// --- Taxonomy ---------------------------------------------------------------

export const getReasonCodes = (o?: RequestOptions) => get<ReasonCodeRegistry>("/taxonomy/reason-codes", o);
export const getStatuses = (o?: RequestOptions) => get<StatusRegistry>("/taxonomy/statuses", o);
export const getRoles = (o?: RequestOptions) => get<RoleRegistry>("/taxonomy/roles", o);

// --- Configuration ----------------------------------------------------------

export const getConfigCatalog = (o?: RequestOptions) => get<ConfigCatalog>("/config/catalog", o);
export const getConfigFile = (configKey: string, o?: RequestOptions) =>
  get<ConfigEntryState>(`/config/files/${encodeURIComponent(configKey)}`, o);
export const getConfigSchema = (configKey: string, o?: RequestOptions) =>
  get<{ config_key: string; schema_path: string | null; schema: unknown; note?: string }>(
    `/config/files/${encodeURIComponent(configKey)}/schema`,
    o,
  );

export const listDrafts = (configKey?: string, o?: RequestOptions) =>
  get<{ drafts: Draft[] }>(
    configKey ? `/config/drafts?config_key=${encodeURIComponent(configKey)}` : "/config/drafts",
    o,
  );
export const createDraft = (
  body: { config_key: string; start_from?: "CURRENT" | "BLANK"; notes?: string },
  o?: RequestOptions,
) => post<Draft>("/config/drafts", body, o);
export const getDraft = (draftId: string, o?: RequestOptions) =>
  get<Draft>(`/config/drafts/${encodeURIComponent(draftId)}`, o);
export const patchDraft = (
  draftId: string,
  body: { content: Record<string, unknown>; notes?: string },
  ifMatch: string,
  o?: RequestOptions,
) => patch<Draft>(`/config/drafts/${encodeURIComponent(draftId)}`, body, { ...o, ifMatch });
export const validateDraft = (draftId: string, runDoctorToo = false, o?: RequestOptions) =>
  post<{ validation: DraftValidation; diff: ConfigDiff; draft: Draft }>(
    `/config/drafts/${encodeURIComponent(draftId)}/validate?run_doctor=${runDoctorToo}`,
    undefined,
    o,
  );
export const getDraftDiff = (draftId: string, o?: RequestOptions) =>
  get<ConfigDiff>(`/config/drafts/${encodeURIComponent(draftId)}/diff`, o);
export const submitDraftForReview = (draftId: string, o?: RequestOptions) =>
  post<{ draft: Draft; approval: Record<string, unknown> }>(
    `/config/drafts/${encodeURIComponent(draftId)}/submit-review`,
    undefined,
    o,
  );
export const withdrawDraft = (draftId: string, o?: RequestOptions) =>
  post<Draft>(`/config/drafts/${encodeURIComponent(draftId)}/withdraw`, undefined, o);
export const promoteDraft = (draftId: string, o?: RequestOptions) =>
  post<Record<string, unknown>>(`/config/drafts/${encodeURIComponent(draftId)}/promote-local`, undefined, o);

// --- Market -----------------------------------------------------------------

export const getMarketReadiness = (o?: RequestOptions) =>
  get<MarketReadiness>("/markets/active/readiness", o);
export const getMarketConfiguration = (o?: RequestOptions) =>
  get<ConfigEntryState>("/markets/active/configuration", o);
export const listMarkets = (o?: RequestOptions) =>
  get<{ markets: Record<string, unknown>[]; total: number }>("/markets", o);

// --- Sources ----------------------------------------------------------------

export const listSources = (o?: RequestOptions) => get<SourceList>("/sources", o);
export const getSource = (sourceId: string, o?: RequestOptions) =>
  get<SourceDetail>(`/sources/${encodeURIComponent(sourceId)}`, o);
export const listActors = (o?: RequestOptions) =>
  get<{ actors: Record<string, unknown>[]; promotion_requirements: string[] }>("/actors", o);

// --- Connections ------------------------------------------------------------

export const listConnections = (o?: RequestOptions) => get<ConnectionList>("/connections", o);
export const testConnection = (connectorId: string, o?: RequestOptions) =>
  post<{ connector: string; result: Record<string, unknown> }>(
    `/connections/${encodeURIComponent(connectorId)}/test`,
    undefined,
    o,
  );

// --- Canonical surfaces (capability-gated) ----------------------------------

export const listLeads = (o?: RequestOptions) => get<LeadInbox>("/leads", o);
export const getDeal = (dealId: string, o?: RequestOptions) =>
  get<Record<string, unknown>>(`/deals/${encodeURIComponent(dealId)}`, o);
export const listApprovals = (o?: RequestOptions) => get<unknown>("/approvals", o);
export const listBuyers = (o?: RequestOptions) => get<unknown>("/buyers", o);
export const listAuditEvents = (o?: RequestOptions) => get<unknown>("/audit/events", o);
export const getOutreachQueue = (o?: RequestOptions) => get<unknown>("/outreach-queue", o);

export type { Envelope };
