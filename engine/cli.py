"""Command-line entry points for the deterministic engine.

Every command is read-only or writes to a caller-named path. Nothing here sends
a message, signs anything, or moves money — those capabilities do not exist in
this codebase.

    python -m engine.cli doctor
    python -m engine.cli check-market
    python -m engine.cli check-source --source-id <id> --purpose ACTIVE_DISCOVERY
    python -m engine.cli check-tool --stage 01_source_ingestion --tool apify_get_run
    python -m engine.cli validate --schema comp_set.schema.json --file artifact.json
    python -m engine.cli underwrite --file inputs.json
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any

from . import __version__, config
from .errors import EngineError
from .policy import events, market_gate, source_gate, tool_allowlist
from .scoring import deal_score
from .underwriting import comps, cost_model, offer_model
from .underwriting.exits import ExitInputs, analyze_exits
from .validation import schema_validator


def _emit(payload: Any) -> None:
    print(json.dumps(payload, indent=2, sort_keys=True, default=str))


# --- doctor -----------------------------------------------------------------

def cmd_doctor(args: argparse.Namespace) -> int:
    """Verify the workspace is internally consistent. Safe to run anywhere."""
    findings: list[dict[str, Any]] = []

    try:
        root = config.workspace_root()
    except EngineError as exc:
        _emit({"ok": False, "error": str(exc)})
        return 2

    required = [
        "_config/market/target_market.yaml",
        "_config/apify/actors.yaml",
        "_config/apify/runtime_policy.yaml",
        "_config/data_sources/registry.yaml",
        "_config/underwriting/comp_policy.yaml",
        "_config/underwriting/repair_model.yaml",
        "_config/underwriting/exit_models.yaml",
        "_config/underwriting/transaction_costs.yaml",
        "_config/scoring/deal_score_model.yaml",
        "_config/scoring/buyer_liquidity_model.yaml",
        "_config/signals/signal_taxonomy.yaml",
        "_config/buyers/buy_box_spec.yaml",
        "_config/buyers/performance_scoring.yaml",
        "_config/contracts/field_map.yaml",
        "_config/contracts/disclosure_matrix.yaml",
        "shared/taxonomies/property_types.yaml",
        "shared/taxonomies/listing_status_map.yaml",
        "orchestration/tool_allowlist.yaml",
        "orchestration/events.yaml",
    ]
    for relative in required:
        path = root / relative
        if not path.exists():
            findings.append({"severity": "ERROR", "check": "config_present", "detail": f"missing {relative}"})
            continue
        try:
            config.load_yaml(relative)
        except EngineError as exc:
            findings.append({"severity": "ERROR", "check": "config_parses", "detail": str(exc)})

    schema_problems = schema_validator.validate_all_schemas()
    for problem in schema_problems:
        findings.append({"severity": "ERROR", "check": "schema_valid", "detail": problem})

    open_schemas = schema_validator.assert_no_additional_properties()
    for name in open_schemas:
        findings.append({"severity": "WARN", "check": "schema_closed",
                         "detail": f"{name} leaves additionalProperties open"})

    for violation in tool_allowlist.assert_no_prohibited_grants():
        findings.append({"severity": "ERROR", "check": "tool_allowlist", "detail": violation})
    for violation in tool_allowlist.assert_tools_declared():
        findings.append({"severity": "ERROR", "check": "tool_declared", "detail": violation})

    for violation in events.assert_registry_consistent():
        findings.append({"severity": "ERROR", "check": "event_registry", "detail": violation})

    for problem in deal_score.assert_model_consistent():
        findings.append({"severity": "ERROR", "check": "deal_score_model", "detail": problem})

    # The comp base method is declared in policy and implemented in code. A label
    # the engine cannot honour must surface here, before it prices a real deal.
    try:
        comps.resolve_base_method()
    except EngineError as exc:
        findings.append({"severity": "ERROR", "check": "comp_base_method", "detail": str(exc)})

    # The offer rule's five steps belong to the acquisition method, so their names
    # live in policy. The engine refuses to name them itself; surface that here.
    try:
        offer_model.sequence_labels()
    except EngineError as exc:
        findings.append({"severity": "ERROR", "check": "offer_sequence", "detail": str(exc)})

    # The unresolved seed Actor must remain blocked.
    for actor in (config.actors().get("actors") or []):
        if actor.get("canonical_name") == "UNRESOLVED" and actor.get("production_enabled"):
            findings.append({"severity": "ERROR", "check": "unresolved_actor",
                             "detail": f"{actor.get('actor_id')} is unresolved but production-enabled"})

    # No source may be enabled without an approver and a review date.
    for entry in (config.source_registry().get("sources") or []):
        if entry.get("enabled") and not entry.get("approved_by"):
            findings.append({"severity": "ERROR", "check": "source_approval",
                             "detail": f"{entry.get('source_id')} is enabled with no recorded approver"})

    # Buyer costs are described in two files. Report every line where they differ,
    # so the gap is visible here and not only on an artifact nobody opens.
    buyer_costs = cost_model.build_cost_model(config.exit_models(), config.transaction_costs())
    for line in buyer_costs.unreconciled:
        findings.append({
            "severity": "WARN", "check": "cost_model_reconciliation",
            "detail": (
                f"{line.category}: transaction_costs.yaml itemizes {line.itemized_percent:.2f}% "
                f"against exit_models.yaml's {line.declared_percent:.2f}%; "
                f"using the higher {line.resolved_percent:.2f}% until reconciled"
            ),
        })
    if not buyer_costs.confirmed_by_title_partner:
        findings.append({
            "severity": "WARN", "check": "cost_model_confirmation",
            "detail": (f"transaction_costs.yaml is {buyer_costs.status}; "
                       "binding offers stay blocked until a title partner confirms it"),
        })

    errors = [f for f in findings if f["severity"] == "ERROR"]
    _emit({
        "ok": not errors,
        "engine_version": __version__,
        "workspace_root": str(root),
        "schema_count": len(schema_validator.list_schemas()),
        "findings": findings,
    })
    return 0 if not errors else 1


# --- gates ------------------------------------------------------------------

def cmd_check_market(args: argparse.Namespace) -> int:
    geography = json.loads(args.geography) if args.geography else None
    result = market_gate.check_market(
        activation_configuration_hash=args.activation_hash,
        required_purpose=args.purpose,
        property_geography=geography,
    )
    _emit(result.as_dict())
    return 0 if result.passed else 1


def cmd_check_source(args: argparse.Namespace) -> int:
    result = source_gate.check_source_run(
        args.source_id,
        purpose=args.purpose,
        requested_fields=args.field or (),
        intends_contact_use=args.contact_use,
        intends_public_display=args.public_display,
    )
    _emit(result.as_dict())
    return 0 if result.passed else 1


def cmd_check_tool(args: argparse.Namespace) -> int:
    decision = tool_allowlist.check_tool(args.tool, args.stage)
    _emit(decision.as_dict())
    return 0 if decision.allowed else 1


# --- validation -------------------------------------------------------------

def cmd_validate(args: argparse.Namespace) -> int:
    artifact = json.loads(Path(args.file).read_text(encoding="utf-8"))
    result = schema_validator.validate_artifact(artifact, args.schema)
    bad_codes = schema_validator.validate_reason_codes(artifact)
    payload = result.to_dict()
    payload["invalid_reason_codes"] = bad_codes
    payload["artifact_sha256"] = schema_validator.artifact_hash(artifact)
    _emit(payload)
    return 0 if result.valid and not bad_codes else 1


def cmd_schemas(args: argparse.Namespace) -> int:
    _emit({"schemas": schema_validator.list_schemas()})
    return 0


# --- underwriting -----------------------------------------------------------

def cmd_underwrite(args: argparse.Namespace) -> int:
    """Run exit economics over a JSON input file.

    Expected keys: property_id, arv_low, arv_base, arv_high, rehab_low,
    rehab_base, rehab_high, and optionally market_rent_base, enabled_exits,
    verified_buyer_in_band, comp_confidence, rehab_binding_eligible.
    """
    data = json.loads(Path(args.file).read_text(encoding="utf-8"))
    inputs = ExitInputs(
        property_id=str(data["property_id"]),
        arv_low=float(data["arv_low"]),
        arv_base=float(data["arv_base"]),
        arv_high=float(data["arv_high"]),
        rehab_low=float(data["rehab_low"]),
        rehab_base=float(data["rehab_base"]),
        rehab_high=float(data["rehab_high"]),
        market_rent_base=data.get("market_rent_base"),
        enabled_exits=tuple(data.get("enabled_exits") or ("ASSIGNMENT", "DOUBLE_CLOSE")),
        verified_buyer_in_band=data.get("verified_buyer_in_band"),
        comp_confidence=data.get("comp_confidence"),
        rehab_binding_eligible=bool(data.get("rehab_binding_eligible", True)),
    )
    analysis = analyze_exits(inputs, stage=args.stage)
    _emit(analysis.to_dict())
    return 0 if analysis.gates_passed else 1


# --- parser -----------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="engine", description="Wholesaling OS deterministic engine")
    parser.add_argument("--version", action="version", version=f"engine {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    doctor = sub.add_parser("doctor", help="verify workspace configuration consistency")
    doctor.set_defaults(func=cmd_doctor)

    market = sub.add_parser("check-market", help="evaluate the market activation gate")
    market.add_argument("--activation-hash")
    market.add_argument("--purpose")
    market.add_argument("--geography", help='JSON, e.g. {"state_code":"TX","city":"Dallas","postal_code":"75201"}')
    market.set_defaults(func=cmd_check_market)

    source = sub.add_parser("check-source", help="evaluate the source authorization gate")
    source.add_argument("--source-id", required=True)
    source.add_argument("--purpose", required=True)
    source.add_argument("--field", action="append")
    source.add_argument("--contact-use", action="store_true")
    source.add_argument("--public-display", action="store_true")
    source.set_defaults(func=cmd_check_source)

    tool = sub.add_parser("check-tool", help="evaluate the stage tool allowlist")
    tool.add_argument("--stage", required=True)
    tool.add_argument("--tool", required=True)
    tool.set_defaults(func=cmd_check_tool)

    validate = sub.add_parser("validate", help="validate an artifact against a schema")
    validate.add_argument("--schema", required=True)
    validate.add_argument("--file", required=True)
    validate.set_defaults(func=cmd_validate)

    schemas = sub.add_parser("schemas", help="list available schemas")
    schemas.set_defaults(func=cmd_schemas)

    underwrite = sub.add_parser("underwrite", help="run exit economics over a JSON input file")
    underwrite.add_argument("--file", required=True)
    underwrite.add_argument("--stage", default="PRELIMINARY", choices=["PRELIMINARY", "FINAL"])
    underwrite.set_defaults(func=cmd_underwrite)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except EngineError as exc:
        _emit({"ok": False, "reason_code": exc.reason_code, "error": exc.message, "context": exc.context})
        return 2
    except FileNotFoundError as exc:
        _emit({"ok": False, "error": str(exc)})
        return 2


if __name__ == "__main__":
    sys.exit(main())
