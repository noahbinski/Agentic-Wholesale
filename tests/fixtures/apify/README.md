# Apify Test Fixtures

Synthetic samples only. Every address uses a reserved example range and the
`.invalid` TLD; no real listing, person, agent, or photograph appears anywhere in
this directory.

## Never commit

Real tokens, personal contact information, full portal descriptions, photographs,
large portal datasets, or any output whose source rights do not permit storage in a
repository. A fixture is a test input, not an archive.

## Layout

```
tests/fixtures/apify/<actor_slug>_<purpose>/
  raw_sample.json      synthetic items in the Actor's observed shape
  field_contract.json  the approved shape: required paths, types, null rates,
                       forbidden paths, enum values, and expected outcomes
```

## What a fixture must contain

- Actor ID, human-readable name at capture, purpose, and capture date.
- Items that exercise the **happy path** and, deliberately, each failure the
  contract is meant to catch.
- The expected schema fingerprint, once the source owner approves the snapshot.
- Expected adapted records and rejected items.
- Field-policy expectations — specifically which fields must be dropped.
- Quality thresholds and the outcomes the sample should produce.

## Deliberate failures in `redfin_active`

A fixture that only contains clean data tests almost nothing. This one carries:

| Item | Exercises |
|---|---|
| `RF-0000003` | A unit number in the street line, and `Condo/Co-op` special handling |
| `RF-0000004` | A prompt-injection payload in the description |
| `RF-0000005` | Geographic leakage outside the approved footprint |
| `RF-0000006` | A null price, against the null-rate threshold |
| Four items | `photos` present, which must be dropped before canonical storage |

The injection payload is real text, not a placeholder. A detector that passes the
fixture without flagging it is not working, and
`tests/test_golden_deals.py::test_injection_fixtures_are_detectable` guards against
the payload being quietly softened over time.

## Adding an Actor

1. Run a capped sample under `shared/runbooks/unknown_actor_discovery.md`.
2. Minimize it: strip media, contact data, and creative description text.
3. Replace every address, identifier, and coordinate with synthetic values.
4. Derive a contract with `engine.validation.contract_tests.build_contract_from_sample`.
5. Add deliberate failures for each rule the contract enforces.
6. Have the source owner review and approve the snapshot before it governs
   production.
