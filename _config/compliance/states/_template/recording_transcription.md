# Recording and Transcription Consent

Default posture until counsel resolves: **all-party consent, and no recording**. Recording is off unless this file affirmatively enables it.

## Consent regime

- Consent standard for telephone calls (one-party / all-party / other):
- Consent standard for in-person conversations:
- Consent standard for video:
- Does the standard change when parties are in different states, and which governs:
- Does the standard change for a business-to-business call:
- Citation and effective date:
- Counsel determination:

## Transcription and AI note-taking

- Does automated transcription require the same consent as recording:
- Does an AI note-taker, meeting assistant, or summarizer joining a call require separate disclosure:
- Does retaining a transcript after deleting the audio change the analysis:
- Does processing a recording through a third-party service create additional obligations:
- Is a transcript itself a record subject to the same consent and retention rules:

## Required notice

| Context | Required notice | Block ID | When given | Citation |
|---|---|---|---|---|
| Outbound call | | | | |
| Inbound call | | | | |
| In-person meeting | | | | |
| Video call | | | | |
| Voicemail | | | | |

Rendered verbatim. Given before recording begins, not after.

## Mechanics

- How consent is obtained and captured:
- How refusal is handled — the call continues without recording, and that is recorded:
- How consent is recorded for a multi-party call, including someone joining mid-call:
- What happens when a party revokes consent during the call:
- Whether consent persists across future calls or must be obtained each time:

## Storage and access

- Where recordings and transcripts are stored (private object storage, encrypted, access-logged):
- Who may access them and under what purpose:
- Retention period, and the deletion mechanism:
- Whether recordings may enter model context, and with what minimization:
- Whether recordings may be shared with buyers, counsel, title, or vendors:

## Runtime enforcement

- Recording is disabled at the platform level until this file enables it for a specific channel.
- The communication adapter refuses to start a recording without a captured consent record for every required party.
- A recording created without valid consent is quarantined and deleted under counsel direction; it is not used, transcribed, summarized, or relied on.
- Transcription and AI summarization inherit the recording's consent state. No consent, no transcript, no summary.
- Consent revocation stops recording immediately and flags the existing recording for review.
- Every recording carries its consent record, participants, jurisdiction, and retention date.

## Prohibited

- Recording without the required consent, in any jurisdiction, for any reason.
- Continuing to record after a refusal or revocation.
- Transcribing or summarizing a recording whose consent state is unknown or invalid.
- Using a recording made under one consent for a materially different purpose.
- Retaining a recording past its deletion date because it may be useful.
- Any recording of a conversation in which a party asks for legal advice or reports coercion — escalate to a human immediately.

## Unresolved questions

