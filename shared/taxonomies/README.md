# Shared Taxonomies

Stable vocabularies. Every stage, schema, and engine module resolves its enumerated values here rather than declaring its own.

| File | Canonical for |
|---|---|
| `statuses.md` | Deal states and reason-code families |
| `deal_state_machine.md` | Legal transitions, holds, backward moves, audit requirements |
| `reason_codes.md` | The complete enumerated reason-code set |
| `property_types.yaml` | Canonical property types, groups, special handling, source mappings |
| `listing_status_map.yaml` | Canonical listing statuses, source mappings, sold-record rules |
| `roles_and_permissions.md` | Roles, permission matrix, separation of duties, agent boundaries |

Signal vocabulary lives in `_config/signals/signal_taxonomy.yaml` — it is policy that changes with market calibration, not a stable shared vocabulary.

## Rules

1. **Identifiers are stable.** Renaming a status, code, or type is a breaking change requiring a migration and a version bump.
2. **Unmapped source values are never guessed.** They resolve to `null` or `UNKNOWN` with a reason code, and the raw value is preserved.
3. **Canonical values are views, not replacements.** Source-specific status, price, timestamp, URL, and identifier survive entity resolution intact.
4. **`UNKNOWN` is a real value.** It is never a default, and it never silently becomes a usable value downstream.
