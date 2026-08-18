# Durable Workflow Pseudocode

Sketches, not an implementation. They exist to pin down the parts that are easy to
get wrong in a durable engine and expensive to discover later: approvals that never
expire, holds that terminate instead of freezing, an opt-out that waits its turn,
and a retry that starts a second paid run.

The engine is Temporal-shaped, but nothing here depends on Temporal specifically.
Any durable executor with signals, timers, and replay has the same hazards.

## The four rules that shape all of it

**Workflow code must be deterministic.** Replay re-executes it from the event
history. `datetime.now()`, `random`, dict iteration over unordered input, and
network calls belong in activities, never in workflow bodies. A non-deterministic
workflow body does not fail loudly — it diverges on replay, which is worse.

**Activities that touch the outside world are keyed.** Replay re-runs them, so every
one reserves an idempotency key first (`engine/policy/idempotency.py`). An activity
that is not keyed must be genuinely pure.

**Policy failures never auto-retry.** A transient timeout retries; a cost cap, a
schema drift, a terms lapse, an access control, an invalid input, or a human
decision does not. `_config/apify/runtime_policy.yaml:retry.automatic_retry_prohibited_for`
is the list, and retrying through it is how a system argues with a gate.

**A hold freezes; it does not end.** `COMPLIANCE_HOLD` and `MARKET_SUSPENDED`
preserve the prior state and restore it on release. A workflow that returns on a
hold has thrown away the deal's position.

---

## Market activation

```python
@workflow.defn
class MarketActivationWorkflow:
    @workflow.run
    async def run(self, proposal_ref: str) -> ActivationResult:
        research = await load_market_research(proposal_ref)
        candidate = await validate_target_market_schema(research.proposed_yaml)

        disqualifiers = await apply_hard_disqualifiers(candidate, research)
        if disqualifiers:
            return ActivationResult.blocked(disqualifiers)          # not an exception

        packs = await validate_policy_title_buyer_and_source_packs(candidate)
        if packs.unresolved:
            # Every disclosure applicability must be resolved in writing.
            # UNRESOLVED blocks; it does not default to not-applicable.
            return ActivationResult.blocked(packs.unresolved)

        hashes = await hash_activation_dependencies(candidate)

        # Two identities, two approvals. Neither may be the other.
        principal = await self.await_approval("PRINCIPAL", hashes.configuration_sha256)
        compliance = await self.await_approval("COMPLIANCE_OWNER", hashes.configuration_sha256)
        if principal.approver_id == compliance.approver_id:
            return ActivationResult.blocked(["SEPARATION_OF_DUTIES"])

        # The database constraint is the real control; this is the friendly refusal.
        return await atomically_activate_market(candidate, hashes, principal, compliance)

    async def await_approval(self, role: str, artifact_sha256: str) -> Approval:
        """Every approval expires. A wait with no timeout is a permanent grant
        waiting to happen."""
        deadline = workflow.now() + APPROVAL_TTL
        got_it = await workflow.wait_condition(
            lambda: self._approvals.get((role, artifact_sha256)) is not None,
            timeout=APPROVAL_TTL,
        )
        if not got_it:
            await emit("ApprovalExpired", role=role, artifact_sha256=artifact_sha256)
            raise ApprovalExpired(role, artifact_sha256)
        return self._approvals[(role, artifact_sha256)]

    @workflow.signal
    def approve(self, role: str, artifact_sha256: str, approval: Approval) -> None:
        # Signals only record. The run loop decides what a recorded approval means.
        self._approvals[(role, artifact_sha256)] = approval
```

---

## Source run

The reconciliation branch is the whole point of this workflow. Apify has no
idempotency header, so a timed-out start has an *unknown* outcome.

```python
@workflow.defn
class SourceRunWorkflow:
    @workflow.run
    async def run(self, request: SourceRunRequest) -> RunResult:
        gate = await preflight_market_source_task_and_budget(request)
        if not gate.approved:
            await emit("SourceRunDenied", reason_codes=gate.reason_codes)
            return RunResult.denied(gate.reason_codes)     # a denial is a success

        key = await build_source_run_key(request)          # includes the input hash
        reservation = await reserve_idempotency_key(key, action_kind="SOURCE_RUN")

        if reservation.outcome == "ALREADY_DONE":
            provider_run = await observe_apify_run(reservation.result_ref)
        elif reservation.outcome == "NEEDS_RECONCILIATION":
            # A prior attempt claimed the key and never recorded a run. Unknown,
            # not failed. Never create here.
            await open_incident("unknown_run_outcome", key=key)
            return RunResult.needs_human(["FRAUD_SECURITY.IDEMPOTENCY_VIOLATION"])
        else:
            provider_run = await start_apify_run(request, gate.caps)
            await record_idempotency_result(key, provider_run.id)   # immediately
            await emit("ApifyRunStarted", run_id=provider_run.id, idempotency_key=key)

        while not provider_run.is_terminal:
            await workflow.sleep(gate.poll_interval)
            provider_run = await observe_apify_run(provider_run.id)

        if not provider_run.succeeded:
            return await classify_and_hold_failed_run(provider_run, gate)

        # A provider success status is not data.
        await emit("ApifyRunSucceededPendingSnapshot", run_id=provider_run.id)
        raw = await stream_dataset_to_private_storage(provider_run.default_dataset_id)
        if not await verify_count_and_sha256(raw):
            return await quarantine_run(provider_run, raw, ["DATA_QUALITY.HASH_VERIFICATION_FAILED"])

        contract = await fingerprint_and_contract_test(raw, gate.schema_snapshot)
        if not contract.passed:
            # The whole batch. There is no partial promotion of a drifted run.
            return await quarantine_run(provider_run, raw, contract.reason_codes)

        adapted = await adapt_filter_and_quality_test(raw, gate.adapter, gate.field_policy)
        if not adapted.passed:
            return await quarantine_run(provider_run, raw, adapted.reason_codes)

        return await atomically_promote_source_records_and_manifest(adapted)

    @workflow.signal
    def kill(self, reason: str) -> None:
        """The per-source kill switch in the Source Operations Console."""
        self._killed = reason
```

**On the webhook path.** A webhook may replace polling, but it does not replace the
loop. Verify the signature, check `(provider, provider_event_id)` against the
replay window, then signal this workflow. A workflow that trusts a webhook without
reconciling the run by ID trusts an unauthenticated caller with its state.

---

## Deal

```python
@workflow.defn
class DealWorkflow:
    def __init__(self) -> None:
        self._suppressed: str | None = None
        self._hold: Hold | None = None
        self._approvals: dict[str, Approval] = {}

    @workflow.run
    async def run(self, deal_id: str, market_hash: str) -> DealResult:
        await require_active_market_hash(deal_id, market_hash)

        for stage in DEAL_STAGES_02_THROUGH_18:
            # Checked every iteration, not once at the top. A suppression that
            # arrives mid-deal must stop the next stage, not the one after it.
            if self._suppressed:
                return await enter_do_not_contact(deal_id, self._suppressed)

            if self._hold:
                await self.wait_for_release(deal_id)       # freezes; does not return

            # The market can lapse mid-deal. Re-checking is cheap; discovering it
            # at contract time is not.
            await require_active_market_hash(deal_id, market_hash)

            inputs = await load_declared_inputs(stage, deal_id)
            result = await execute_stage_activity(stage, inputs)
            await validate_schema_provenance_policy_and_market_hash(result)

            if result.status in {"blocked", "quarantined", "needs_human"}:
                await emit("StageBlocked", stage=stage.name, **result.stop.to_dict())
                return await record_hold(result)           # a stop is a valid end

            if stage.requires_human_gate:
                approval = await self.await_stage_approval(stage.name, result.artifact_sha256)
                if approval is None:
                    return DealResult.expired(stage.name)
                await validate_approval(approval, result)

            await commit_stage_artifact(result)
            await emit("StageCompleted", stage=stage.name, artifact=result.artifact_sha256)

        return await close_and_reconcile(deal_id)

    async def await_stage_approval(self, stage: str, artifact_sha256: str) -> Approval | None:
        # Bind the loop variables now. A lambda closing over `stage` inside the
        # loop reads whatever `stage` became by the time it runs — a real bug in
        # the earlier draft of this file, and one that surfaces as approving the
        # wrong artifact rather than as an error.
        wanted = (stage, artifact_sha256)
        await emit("ApprovalRequested", stage=stage, artifact_sha256=artifact_sha256)
        granted = await workflow.wait_condition(
            lambda: wanted in self._approvals or self._suppressed is not None,
            timeout=APPROVAL_TTL,
        )
        if self._suppressed:
            return None
        if not granted:
            await emit("ApprovalExpired", stage=stage, artifact_sha256=artifact_sha256)
            return None
        return self._approvals[wanted]

    async def wait_for_release(self, deal_id: str) -> None:
        """A hold preserves the deal's position and restores it on release."""
        prior = await current_state(deal_id)
        await apply_hold(deal_id, self._hold, prior_state=prior)
        await workflow.wait_condition(lambda: self._hold is None)
        await restore_state(deal_id, prior)

    @workflow.signal
    def opt_out(self, evidence_ref: str) -> None:
        """Absorbing, from any state, ahead of everything else.

        A signal handler cannot await, so it only sets the flag; the run loop acts
        on it at the next boundary. The send path re-verifies suppression at
        dispatch, so a message queued before this arrives still does not go out.
        """
        self._suppressed = evidence_ref

    @workflow.signal
    def hold(self, hold: Hold) -> None:
        self._hold = hold

    @workflow.signal
    def release(self, approval: Approval) -> None:
        self._hold = None

    @workflow.signal
    def approve(self, stage: str, artifact_sha256: str, approval: Approval) -> None:
        self._approvals[(stage, artifact_sha256)] = approval
```

---

## Versioning

Workflows outlive their code. A deal started under one revision may still be
running when the next deploys, and replay will execute the *new* code against the
*old* history.

```python
if workflow.patched("stage-11-cost-model-reconciliation"):
    result = await execute_stage_activity(stage, inputs)     # new path
else:
    result = await execute_stage_activity_legacy(stage, inputs)
```

Retire a patch only when no open workflow predates it. `docs/FAILURE_MODES.md`
covers what a premature retirement looks like from the outside.

## Cancellation and compensation

Cancellation is cooperative. On cancel, a workflow finishes the activity in flight,
writes its stop with a reason code, and leaves the deal in a state the ledger
explains — it does not abandon a half-written artifact.

There is nothing to compensate for a send, a signature, a wire, or a payment,
because none of those capabilities exist in this system
(`orchestration/tool_allowlist.yaml:never_granted`). The only external effects a
workflow can produce are source runs and provider queries, and both are keyed. That
is deliberate: compensation logic for irreversible acts is a design that has already
accepted it will sometimes perform them wrongly.

## Deadlines

Contract deadlines are timers in their own workflow, not `sleep` calls inside the
deal workflow. A deal that holds, cancels, or fails must not silently take its
deadlines with it — the obligations survive the process that noticed them.

## What to test

Replay determinism against recorded histories. An approval that expires mid-wait.
An opt-out signal arriving between two stages, and again during an approval wait.
A hold applied and released, confirming the prior state returns. A source retry
after a start timeout, confirming one provider run.
`tests/test_idempotency.py` covers the last of these against the real protocol.
