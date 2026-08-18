# Shared Schemas

Validation contracts for every artifact that crosses a stage boundary. A stage output that fails its schema is a stage failure, not a warning.

## By stage

| Stage | Schema |
|---|---|
| 00 | `market_configuration.schema.json`, `actor_registry.schema.json`, `approval.schema.json` |
| 01 | `apify_run_manifest.schema.json`, `source_record.schema.json` |
| 02 | `canonical_property.schema.json`, `entity_resolution.schema.json` |
| 03 | `canonical_property.schema.json` (enriched), `field_provenance.schema.json` |
| 04 | `signal_assessment.schema.json` |
| 05 | `comp_set.schema.json`, `repair_estimate.schema.json`, `exit_analysis.schema.json`, `rule_offer.schema.json`, `underwriting.schema.json` |
| 06 | `deal_score.schema.json`, `buyer_liquidity_snapshot.schema.json` |
| 07 | `compliance_decision.schema.json` |
| 08 | `outreach_plan.schema.json` |
| 09 | `conversation.schema.json` |
| 10 | `verified_deal_facts.schema.json` |
| 11–12 | `exit_analysis.schema.json`, `rule_offer.schema.json`, `offer_packet.schema.json` |
| 13 | `executed_contract_manifest.schema.json` |
| 14 | `due_diligence.schema.json` |
| 15–16 | `buyer_profile.schema.json`, `buy_box.schema.json`, `disposition.schema.json` |
| 17 | `settlement_reconciliation.schema.json` |
| 18 | `postmortem.schema.json` |
| All | `stage_result.schema.json`, `deal_manifest.schema.json`, `event_envelope.schema.json`, `audit_event.schema.json`, `field_provenance.schema.json` |

## Conventions

**`additionalProperties: false` everywhere.** An unexpected key is a defect. Extending a schema is a versioned change.

**`field_provenance.schema.json` is the base type** for any material derived value. Where a schema references it, that field carries value, status, evidence, versions, and confidence — not a bare number.

**Nulls are meaningful.** A null value requires a `null_reason` reason code. Absent and zero are different, and both are different from unknown.

**Reason codes are enumerated.** Every `reason_codes` array draws from `../taxonomies/reason_codes.md`. A code outside that list fails validation.

**Versions are recorded, not assumed.** Every artifact names the policy, adapter, calculation, model, and prompt versions it consumed, so a past decision can be replayed exactly.

**Constraints that encode policy** appear as schema constraints where possible — `is_probability: false` on a deal score, `platform_generated_instructions: false` on wire controls, `binding_offer_eligible: false` on a screening repair estimate. A policy expressible as a type constraint should be one.

## Validation

`engine/validation/schema_validator.py` loads this directory and validates artifacts. `tests/` asserts every schema is itself valid, that every example fixture validates, and that known-bad fixtures fail for the expected reason.

Cross-file `$ref` uses relative filenames within this directory.
