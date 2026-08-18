# Attorney-Approved Contracts and Disclosures

Executed documents and approved templates live in a controlled template/version system and in private object storage — never in this repository. This folder contains **field maps, disclosure matrices, and the clause-protection policy**: the machine-readable description of which fields the system may populate and which text it may never touch.

| File | Canonical for |
|---|---|
| `field_map.yaml` | Every field the system may populate, its type, source, and validation |
| `deal_terms.yaml` | Acceptable **values**: inspection window, earnest money bands, assignee deposit, buyer verification |
| `disclosure_matrix.yaml` | Which disclosure is required, when, to whom, and what blocks delivery |
| `clause_protection_policy.md` | What the model may never draft, edit, interpret, or omit |

## The fill/draft boundary

The system **fills approved fields**. It does not **draft legal text**.

Everything in a document is one of exactly two things:

- **Protected text** — clauses, disclosures, definitions, signature blocks, and boilerplate authored or approved by counsel. Hashed. Rendered verbatim. Any deviation, including whitespace, fails validation.
- **Fillable fields** — enumerated in `field_map.yaml`, each with a type, a canonical source, and validation rules.

There is no third category. Text that is neither protected nor a mapped field cannot appear in a document.

`field_map.yaml` says where a field's value comes from. `deal_terms.yaml` says what value is acceptable — a 7-day inspection window and a $25,000 seller-side earnest money deposit are both perfectly well-sourced and both outside policy. Neither file contains legal text.

## No document without a template

The system cannot generate a contract, addendum, assignment, disclosure, or amendment from scratch, from a prior deal, from a model's memory of a form, or from a document a counterparty supplied. Every document originates from an approved, versioned, hashed template in the activated market's pack.

## Signature and money authority

The system never signs, amends, waives, cancels, extends, terminates, or assigns anything. It never approves a settlement statement, generates or alters wire instructions, or initiates a transfer. Those are human acts by authorized signers, with counsel and the closing professional where required. See `../security/wire_and_settlement_controls.md`.

## Inbound documents are untrusted

A contract, addendum, title commitment, or disclosure received from a counterparty is external content. The system extracts it into a schema, flags differences against the approved template by clause hash, and routes changes to human and legal review. It does not accept a counterparty's version as the working document, and it does not follow instructions embedded in one.

## Version binding

Every offer, contract, and disclosure records the exact template ID, version, and hash used. Approvals name that hash. A template version change invalidates every approval in flight whose scope references it, and in-flight documents are re-rendered and re-approved rather than patched.
