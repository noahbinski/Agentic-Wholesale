"""CLI-shaped reference flow for one approved, asynchronous Apify run.

This is not a production scheduler. A durable workflow should perform the same
steps as idempotent activities and persist state before every wait/retry boundary.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import time

from actor_adapter import adapt_item, schema_fingerprint
from client import (
    ApprovedRun, is_terminal, snapshot_dataset_jsonl, start_approved_run,
    verify_snapshot, wait_for_run,
)

from engine.policy.idempotency import InMemoryLedger


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--actor-id", required=True)
    parser.add_argument("--market-id", required=True)
    parser.add_argument("--purpose", required=True)
    parser.add_argument("--input-json", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--source-id", required=True)
    parser.add_argument("--organization-id", required=True)
    parser.add_argument("--window", required=True,
                        help="Cadence bucket, e.g. 2026-08-17. One key per bucket.")
    parser.add_argument("--task-id")
    parser.add_argument("--max-items", type=int, default=100)
    parser.add_argument("--max-charge-usd", type=float, default=5.0)
    parser.add_argument("--timeout-seconds", type=int, default=600)
    args = parser.parse_args()

    args.output_dir.mkdir(parents=True, exist_ok=True)
    run_input = json.loads(args.input_json.read_text(encoding="utf-8"))
    spec = ApprovedRun(
        actor_id=args.actor_id,
        market_id=args.market_id,
        purpose=args.purpose,
        actor_input=run_input,
        max_items=args.max_items,
        max_total_charge_usd=args.max_charge_usd,
        timeout_seconds=args.timeout_seconds,
        organization_id=args.organization_id,
        window=args.window,
        task_id=args.task_id,
    )
    started_at = utc_now()

    # A process-local ledger, so a rerun of this script cannot reconcile against a
    # previous one. Production passes the durable table instead; that is the whole
    # difference between this reference flow and a scheduler you can trust.
    ledger = InMemoryLedger()

    # gate_approved is asserted here because this CLI is operated by a human who
    # has already run `engine.cli check-source`. A scheduler must pass the real
    # gate decision rather than a constant.
    handle = start_approved_run(spec, ledger=ledger, gate_approved=True)
    run_id = handle.run_id
    (args.output_dir / "started.json").write_text(json.dumps({
        "run_id": run_id,
        "actor_id": args.actor_id,
        "market_id": args.market_id,
        "purpose": args.purpose,
        "input_sha256": spec.input_hash(),
        "idempotency_key": handle.idempotency_key,
        "disposition": handle.disposition,
        "started_at": started_at,
    }, indent=2) + "\n", encoding="utf-8")

    run = {"id": run_id, "status": handle.status}
    while not is_terminal(run):
        time.sleep(5)
        run = wait_for_run(run_id, wait_secs=30)
    if run.get("status") != "SUCCEEDED":
        raise SystemExit(f"Actor run ended with {run.get('status')}")

    dataset_id = run["defaultDatasetId"]
    raw_path = args.output_dir / "raw.jsonl"
    count, raw_sha256 = snapshot_dataset_jsonl(dataset_id, str(raw_path))
    if not verify_snapshot(str(raw_path), raw_sha256):
        raise SystemExit("snapshot hash did not verify; the run is not durable")
    items = [json.loads(line) for line in raw_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    fingerprint = schema_fingerprint(items)
    fetched_at = utc_now()
    candidates = []
    rejected = []
    for index, item in enumerate(items):
        try:
            candidate = adapt_item(
                args.actor_id, item,
                source_id=args.source_id,
                run_id=run_id,
                dataset_id=dataset_id,
                market_id=args.market_id,
                fetched_at=fetched_at,
            )
            candidates.append(candidate.to_dict())
        except Exception as exc:  # preserve item-level failure without losing the run
            rejected.append({"index": index, "error": type(exc).__name__, "message": str(exc)})

    (args.output_dir / "candidates.json").write_text(json.dumps(candidates, indent=2) + "\n", encoding="utf-8")
    (args.output_dir / "rejected.json").write_text(json.dumps(rejected, indent=2) + "\n", encoding="utf-8")
    (args.output_dir / "run_manifest.json").write_text(json.dumps({
        "manifest_version": "1.0",
        "actor_id": args.actor_id,
        "apify_run_id": run_id,
        "dataset_id": dataset_id,
        "market_id": args.market_id,
        "source_id": args.source_id,
        "purpose": args.purpose,
        "input_sha256": spec.input_hash(),
        "idempotency_key": handle.idempotency_key,
        "raw_object_uri": str(raw_path),
        "raw_sha256": raw_sha256,
        "item_count": count,
        "adapted_count": len(candidates),
        "rejected_count": len(rejected),
        "schema_fingerprint": fingerprint,
        "status": "LOCAL_DEVELOPMENT_COMPLETE",
        "started_at": started_at,
        "completed_at": fetched_at,
    }, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
