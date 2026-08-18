# Stage 03 — Property, Ownership, and Contact Enrichment: Local References

Layer 3 material **specific to this stage**. Canonical facts live in the files listed
under "Loads from" and are never restated here — a number appearing in both places
is a defect.

## Loads from

- `_config/data_sources/registry.yaml` — provider contracts and field allowlists
- `_config/compliance/federal/privacy_and_retention.md`
- `_config/security/pii_retention.md` — data classes and minimization
- `_config/compliance/states/<STATE>/privacy_retention_deletion.md`

## What belongs here

Provider contract summaries, field-level permitted-use notes, spend observations,
and right-party confidence calibration notes.

## Stage-local aids

**The separation that matters.** Owner identity comes from ownership evidence.
A contact candidate is a hypothesis about reachability with its own confidence.
Merging them prematurely is how the wrong person gets a call about their
neighbour's house.

**Before any enrichment call:**

- [ ] The provider contract permits this purpose and these fields
- [ ] The spend cap covers the call and the cache was checked first
- [ ] The fields requested are the minimum the purpose requires
- [ ] Retention is computed and set at write time, not later

**Never infer** a sensitive trait, family circumstance, health status, or any
protected characteristic — see `_config/signals/prohibited_features.md`. A vendor
score whose feature list is undisclosed cannot be used as a targeting variable.
