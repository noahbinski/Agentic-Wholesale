# Actor Schema Snapshots

For each promoted Actor/build, store:

- fetched Actor details and input schema;
- representative raw output sample with sensitive content minimized;
- generated output JSON Schema;
- schema fingerprint;
- field inventory and required-path contract;
- adapter version;
- bakeoff date, market, run IDs, costs, and reviewer;
- approved build/tag and next review date.

Naming pattern:

```text
<actor_id>/<YYYY-MM-DD>/<build>/input_schema.json
<actor_id>/<YYYY-MM-DD>/<build>/output_schema.json
<actor_id>/<YYYY-MM-DD>/<build>/field_contract.yaml
<actor_id>/<YYYY-MM-DD>/<build>/approval.json
```

Do not store tokens. Production output that differs materially is quarantined until this snapshot and adapter are reviewed.
