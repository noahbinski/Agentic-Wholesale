"use client";

import { useRouter } from "next/navigation";
import { useState, useTransition } from "react";

import {
  ApiProblem,
  createDraft,
  submitDraftForReview,
  validateDraft,
  withdrawDraft,
} from "@wholesale-os/api-client";
import { StatusBadge } from "@wholesale-os/ui";

/**
 * Draft lifecycle controls.
 *
 * Each action reports the server's answer verbatim, including a refusal. In
 * particular, a separation-of-duties block is rendered as the policy decision it
 * is, with its owner and required evidence — not as a generic failure toast.
 */
export function DraftActions({
  configKey,
  editable,
  draftId,
  draftState,
  validated,
}: {
  configKey: string;
  editable: boolean;
  draftId?: string;
  draftState?: string;
  validated?: boolean;
}) {
  const router = useRouter();
  const [pending, startTransition] = useTransition();
  const [problem, setProblem] = useState<ApiProblem | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  function run(action: () => Promise<unknown>, success: string) {
    setProblem(null);
    setMessage(null);
    startTransition(async () => {
      try {
        await action();
        setMessage(success);
        router.refresh();
      } catch (error) {
        if (error instanceof ApiProblem) setProblem(error);
        else setMessage(error instanceof Error ? error.message : "Unexpected failure.");
      }
    });
  }

  if (!editable) {
    return (
      <p className="text-meta text-ink-secondary">
        Protected. Changes to this file go through counsel review, not a form.
      </p>
    );
  }

  return (
    <div>
      <div className="flex flex-wrap items-center gap-2">
        {!draftId ? (
          <>
            <button
              type="button"
              disabled={pending}
              onClick={() =>
                run(
                  () => createDraft({ config_key: configKey, start_from: "CURRENT" }),
                  "Draft created from the current canonical content.",
                )
              }
              className="rounded-sm bg-action px-3 py-1.5 font-medium text-ink-inverse hover:bg-action-hover disabled:opacity-60"
            >
              Draft from current
            </button>
            <button
              type="button"
              disabled={pending}
              onClick={() =>
                run(
                  () => createDraft({ config_key: configKey, start_from: "BLANK" }),
                  "Blank draft created.",
                )
              }
              className="rounded-sm border border-line px-3 py-1.5 font-medium text-ink hover:bg-surface-sunken disabled:opacity-60"
            >
              Start blank
            </button>
          </>
        ) : (
          <>
            <button
              type="button"
              disabled={pending}
              onClick={() =>
                run(() => validateDraft(draftId, false), "Validation complete. See the result below.")
              }
              className="rounded-sm bg-action px-3 py-1.5 font-medium text-ink-inverse hover:bg-action-hover disabled:opacity-60"
            >
              Validate draft
            </button>
            <button
              type="button"
              disabled={pending || !validated || draftState === "IN_REVIEW"}
              title={
                validated
                  ? undefined
                  : "Validation must pass before a draft can be submitted for review."
              }
              onClick={() =>
                run(
                  () => submitDraftForReview(draftId),
                  "Submitted. Approval binds to the proposed hash.",
                )
              }
              className="rounded-sm border border-line px-3 py-1.5 font-medium text-ink hover:bg-surface-sunken disabled:opacity-50"
            >
              Submit for review
            </button>
            <button
              type="button"
              disabled={pending}
              onClick={() => run(() => withdrawDraft(draftId), "Draft withdrawn.")}
              className="rounded-sm border border-line px-3 py-1.5 text-ink hover:bg-surface-sunken disabled:opacity-60"
            >
              Withdraw
            </button>
          </>
        )}
        {pending ? <span className="text-meta text-ink-secondary">Working…</span> : null}
      </div>

      {message ? (
        <p role="status" className="mt-2 text-meta text-success">
          {message}
        </p>
      ) : null}

      {problem ? (
        <div
          role="alert"
          className="mt-3 rounded-sm border border-critical/30 bg-critical-subtle p-3"
        >
          <div className="flex flex-wrap items-center gap-2">
            <StatusBadge
              tone="critical"
              label={problem.isPolicyBlock ? "Blocked by policy" : problem.body.title}
              size="sm"
            />
            {problem.reasonCodes.map((code) => (
              <code key={code} className="wos-mono text-critical">
                {code}
              </code>
            ))}
          </div>
          <p className="mt-2 text-critical">{problem.body.detail}</p>
          {problem.body.resolution.map((resolution, index) => (
            <div key={index} className="mt-2 border-t border-critical/20 pt-2 text-meta">
              {resolution.detail ? <p className="text-ink">{resolution.detail}</p> : null}
              {resolution.owner_role ? (
                <p className="mt-1 text-ink-secondary">Owner: {resolution.owner_role}</p>
              ) : null}
              {resolution.required_evidence?.length ? (
                <ul className="mt-1 list-disc space-y-0.5 pl-5 text-ink-secondary">
                  {resolution.required_evidence.map((item) => (
                    <li key={item}>{item}</li>
                  ))}
                </ul>
              ) : null}
            </div>
          ))}
        </div>
      ) : null}
    </div>
  );
}
