# Glossary

Terms as this system uses them. Where a term has a loose industry meaning and a precise meaning here, the precise one governs.

**A–B contract** — The purchase agreement between the seller (A) and the operator as principal buyer (B).

**B–C exit** — Transferring the operator's position to an end buyer (C), by assignment or by a second closing.

**Activation record** — The signed Stage 00 artifact binding a market configuration hash, policy pack, credentials, title partner, source approvals, and buyer threshold. Stage 01 refuses to run without a match.

**Adapter** — Source-specific code mapping one Actor's raw output into the canonical envelope. One adapter per Actor; never a shared "best guess" mapper.

**Assignment fee** — The residual after the buyer's economics are satisfied. Never an input that raises the contract price.

**Buy-box cell** — The intersection of submarket, property type, price band, condition profile, and buyer strategy. Liquidity is measured per cell, never per market.

**Comp candidate** — A sold record retrieved from any source. It becomes usable **sale evidence** only after meeting the corroboration standard.

**Confidence** — A recorded 0–1 value attached to a fact, estimate, or match, always with the evidence that produced it. Never a model's impression.

**Contract test** — The per-Actor suite establishing required paths, types, enums, rates, and reconciliation. Failure quarantines the whole run.

**Corroboration** — Independent support from a genuinely separate source. Two portals republishing the same upstream feed are one source.

**Disclosure block** — Named, versioned, hashed legal text approved by counsel for one jurisdiction, channel, and situation. Rendered verbatim.

**Draft zone** — The bounded region of a template a model may compose, subject to a claim allowlist and human approval.

**Eligibility decision** — A signed, expiring Stage 07 determination for one contact and one channel. Re-verified at send time, not at queue time.

**Equitable interest** — The contractual interest the operator holds before closing. What is marketed in disposition where the operator does not hold title.

**Evidence tier** — The strength class of a fact's support, from primary record down to inference. Drives confidence and gates.

**Fact / Hypothesis / Unknown** — The only three kinds of signal. A fact is reproducible from named inputs. A hypothesis cites evidence and may never become a deal fact. Unknown is a valid, publishable result.

**Field provenance** — Per-field record of value, source records, source paths, fetch time, transformation version, model and prompt versions, confidence, and approver.

**Hard gate** — A deterministic stop with a reason code. Not a heavily weighted feature, and it has no override path for any identity.

**Idempotency key** — Deterministic key preventing a retry from duplicating an external action. Includes the approved draft hash where content matters.

**Kill switch** — Immediate disable of a source, task, or channel, independent of the workflow that uses it.

**Layer 0–4** — ICM context layers: workspace identity, workflow routing, stage contract, stable references, per-run artifacts.

**MAO** — Maximum allowable offer. The **buyer's** MAO is computed first; the operator's maximum contract price is derived from it.

**Market pack** — The counsel-certified per-jurisdiction policy directory. Incomplete blocks activation; expired suspends the market.

**One fact, one home** — Every editable fact has exactly one canonical location. Everything else references its version and hash.

**Permitted-use decision** — Per-record determination of what may be done with it, derived from its source registry entry. Presence in the system is never permission.

**Protected text** — Counsel-approved clauses and disclosures, hashed and rendered verbatim. The model may read it; never write it.

**Provenance** — The chain from an output value back through calculation, stage contract, policy version, input artifact, source record, raw object, and human approval.

**Quarantine** — Isolation of a source batch on drift, quality failure, or rights uncertainty. The raw snapshot is kept; nothing promotes downstream.

**Reason code** — The stable `FAMILY.SPECIFIC` identifier on every block, hold, rejection, and escalation.

**Right-party confidence** — How confident the system is that a contact candidate belongs to the actual owner. Separate from owner identity.

**Schema fingerprint** — Hash of the recursively observed field paths and types in an Actor's output. Mismatch quarantines.

**Screening estimate** — A per-square-foot repair band for triage only. Structurally barred from supporting a binding offer.

**Source envelope** — The lossless wrapper preserving a raw item's pointer, hash, source identity, and fetch context through normalization.

**Source-risk tier** — A (licensed) · B (government/open) · C (conditional portal scraper) · D (blocked). Actor availability never changes a tier.

**Stage contract** — A stage's Layer 2 `CONTEXT.md`: objective, inputs, deterministic process, agent process, outputs, verify, stop conditions, human gate, allowed tools, prohibited actions, retry/SLA, provenance.

**Stop condition** — A named circumstance under which a stage must halt rather than improvise. Returning `blocked` is success.

**Suppression** — Entity-wide contact block from any opt-out on any channel. Survives deletion of the underlying contact data.

**Verified buyer** — A buyer currently satisfying every item in `_config/buyers/qualification.md`. Anything less is `UNVERIFIED` and does not count toward depth.

**Wholetail** — Acquiring and reselling with minimal work, taking title. A distinct exit with its own economics, not a variant of assignment.
