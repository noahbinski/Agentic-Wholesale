# Disclosure Blocks

A **disclosure block** is a named, versioned, immutable piece of text that counsel approved for one jurisdiction, one channel, and one situation. Templates reference blocks by ID. Neither the model nor an operator may edit, paraphrase, shorten, reorder within, or conditionally omit a block.

## Structure

```
block_id:            <STATE>.<CHANNEL>.<SITUATION>.v<N>
jurisdiction:        state / county / city
channel:             CALL | VOICEMAIL | EMAIL | SMS | MAIL | DOCUMENT | LISTING
situation:           FIRST_CONTACT | OFFER | CONTRACT | ASSIGNMENT | DISPOSITION | ...
approved_by:         counsel name and date
effective_at:        date
review_by:           date
text:                exact required language
placement:           where in the message it must appear
must_precede:        events this block must come before (e.g. contract execution)
```

Blocks live in the activated market pack under `_config/compliance/states/<STATE>/attorney_approved_templates/`. This file defines the mechanism; it contains no legal text, because legal text has one home and it is the certified market pack.

## Categories the market pack must populate

The pack is incomplete — and the market cannot activate — until counsel has ruled on each of these, either supplying the block or recording in writing that none is required:

**Role and interest**
- Operator is a principal buyer / wholesaler, not a licensed broker or agent acting for the seller.
- What is being marketed: an equitable or contractual interest, not owned real property.
- Intent to assign or resell the contract, and to profit from doing so.

**Seller-side**
- Pre-contract disclosure of wholesaler status, where required, with its required timing.
- Assignment and equitable-interest disclosure, with required signature and timing.
- Registration or license number and issuing authority, where required.
- Seller cancellation, rescission, or cooling-off rights, with the exact period and method.
- Distressed-seller, foreclosure, or home-equity-purchase disclosures where triggered.
- Owner-occupied-specific disclosures where the jurisdiction distinguishes them.

**Buyer-side**
- Disclosure that the operator holds a contractual interest rather than title.
- Assignment fee treatment and settlement disclosure.
- Property condition and information limitations; no representation of independent verification.

**Channel**
- Caller identification and purpose language.
- Opt-out instruction and honoring period, per channel.
- Commercial email sender identity, advertising nature, and physical postal address.
- Recording or transcription consent language for the applicable consent regime.

**Advertising**
- Required equitable-interest language for any public or semi-public marketing.
- Prohibited claims list for the jurisdiction.

## Enforcement

1. A template declares the block IDs it requires.
2. The renderer inserts block text verbatim from the certified pack.
3. The send adapter recomputes which blocks are required from the eligibility decision, the deal's situation, and the market pack, then verifies each required block is present and byte-exact in the rendered body.
4. A missing, altered, expired, or out-of-position block is a hard send failure.
5. Timing-bound blocks (`must_precede`) are checked against the deal's event timeline, not merely against the document.

## Change control

Editing a block creates a new version. Existing approvals whose scope names the old version are invalidated. In-flight drafts are re-rendered and re-approved. Blocks are never hotfixed in place, because the audit trail must be able to show exactly what a specific recipient saw on a specific date.

## Prohibited

- Model-generated, paraphrased, translated, or summarized disclosure text.
- Conditional omission because a block "does not seem to apply" — that determination belongs to counsel, encoded in the pack's applicability rules.
- Placing required language in an attachment, image, link, or footer where the pack requires it inline.
- Formatting that obscures a block: collapsed sections, low-contrast text, or scroll-hidden placement.
