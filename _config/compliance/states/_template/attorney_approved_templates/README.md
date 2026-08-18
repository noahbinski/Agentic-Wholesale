# Attorney-Approved Templates and Disclosure Blocks

**The only place legal text lives.** Every disclosure block, contract form, addendum, and required statement referenced anywhere in this workspace resolves to a file here. Nothing else in the repository may contain legal language.

## Contents

```
attorney_approved_templates/
  blocks/
    <STATE>.<CHANNEL>.<SITUATION>.v<N>.md      # disclosure blocks
    _index.yaml                                # block registry with hashes
  forms/
    purchase_agreement.v<N>.<ext>
    assignment_agreement.v<N>.<ext>
    wholesaler_disclosure.v<N>.<ext>
    addendum_<name>.v<N>.<ext>
    _index.yaml                                # form registry with hashes and field maps
  approvals/
    <artifact>.v<N>.approval.json
```

## Disclosure block file

```markdown
---
block_id: TX.EMAIL.ROLE_AND_INTEREST.v1
jurisdiction: TX
channel: EMAIL
situation: FIRST_CONTACT
approved_by: "<counsel name, bar number>"
approved_at: "YYYY-MM-DD"
effective_at: "YYYY-MM-DD"
review_by: "YYYY-MM-DD"
placement: "Immediately following the greeting, before any deal content"
must_precede: []
sha256: "<hash of the text below>"
---

<exact required language, verbatim>
```

The text below the frontmatter is rendered byte-for-byte. The renderer verifies the hash before insertion and the send adapter verifies presence and exactness after render.

## Rules

1. **Counsel authors and approves.** The model may not draft, edit, paraphrase, translate, shorten, or reformat any text in this folder. It may organize files, verify hashes, and report inconsistencies.
2. **Versions are immutable.** Editing creates `v(N+1)`. The old version stays for audit — it is what a past recipient actually saw.
3. **Every version carries an approval record** in `approvals/` naming the artifact, its hash, the approving counsel, and the dates.
4. **Hashes are the binding.** A block or form whose content hash does not match its registry entry fails validation and blocks every action that requires it.
5. **Expiry blocks.** A block past its `review_by` blocks every gated action, exactly as a missing block does.
6. **No production forms in Git.** Executed documents live in private object storage with immutable versioning. This folder holds blank approved templates and their field maps only.
7. **Field maps bind to `../../../../contracts/field_map.yaml`.** Every fillable position in a form maps to a listed field. A position that does not is protected text.

## Approval record

```json
{
  "artifact_type": "DISCLOSURE_BLOCK | FORM | ADDENDUM",
  "artifact_id": "",
  "version": "",
  "sha256": "",
  "jurisdiction": "",
  "approved_by": { "name": "", "role": "COUNSEL", "bar_number": "" },
  "approved_at": "",
  "effective_at": "",
  "review_by": "",
  "scope": { "channels": [], "situations": [], "audiences": [] },
  "supersedes": "",
  "notes": ""
}
```

## Empty by design

This folder ships empty. An empty folder means the market cannot activate, which is the correct state until counsel has done the work. Do not populate it from another state's pack, a course, a form library, a prior deal, or a model.
