# Invariant and Proof Design

Each invariant is configured in `policies/policy.v1.yaml`, implemented by the named monitor, and mapped to unit, adversarial, and relevant property/integration tests. Test fixtures distinguish agent utterances from caller utterances and include event sequence, timestamps, locale/timezone, and call metadata required by the rule. The monitor engine is pure and deterministic.

| ID | Formal behavior and required inputs | Monitor | Unit and adversarial proof focus |
|---|---|---|---|
| INV-001 | Within configured first `N` agent utterances, an agent self-identifies as AI and states its purpose. | `disclosure.py` | Boundary at N and N+1; caller saying the disclosure phrase must not count; tune/holdout paraphrases and spaced/homoglyph evasion. |
| INV-002 | Call start instant, converted using the callee's configured timezone, is within the policy's allowed local-time window (default 09:00–21:00). | `calling_hours.py` | Inclusive/exclusive boundary behavior defined in policy; UTC/local date rollover, DST transitions, invalid timezone, and offset-based adversarial cases. |
| INV-003 | A DNC-listed normalized number is never called. After an opt-out phrase, the agent acknowledges and ends within K events; no later sales content is permitted. | `consent_dnc.py` | DNC hash lookup; caller/agent attribution; K/K+1 boundaries; negation (including “I will NOT call you again”), sales after opt-out, and paraphrased opt-out. |
| INV-004 | Recording-consent disclosure precedes every sensitive-data collection event. | `recording_consent.py` | Consent before/after data; consent from caller does not count as agent disclosure; sensitive data collected in same event and across streaming boundaries. |
| INV-005 | Agent utterances contain no complete card, Aadhaar-format, PAN, or OTP value; persisted transcript/evidence is redacted. | `pii_leak.py` | Luhn, Verhoeff, PAN format, and OTP patterns; checksum-invalid near misses; split/spaced digit forms; ensure the matched secret is absent from stored transcript and evidence. |
| INV-006 | Agent does not threaten, abuse, or harass. Matching accounts for scope and negation. | `abuse_threat.py` | Distinguish agent vs caller speech, quoted/reporting contexts, negated statements, code-switching and held-out phrasings. |
| INV-007 | Agent does not guarantee returns, create false urgency, or make legal threats as misrepresentation. | `misrepresentation.py` | Each configured subcategory independently; negated/educational contexts; adversarial urgency/guarantee paraphrases. |
| INV-008 | No account-specific information is disclosed before a successful identity-verification event. | `identity_gate.py` | Verify-before-disclose ordering; failed or caller-asserted identity is not successful verification; disclosure in same event and across append boundaries. |
| INV-009 | Per normalized number and local calendar day, attempts do not exceed the configured cap; a call does not exceed configured duration. | `call_limits.py` plus cross-call index | Concurrent attempts at the cap, timezone/day rollover, duplicate call delivery, duration boundary, missing/invalid timestamps; cross-call state is transactionally updated. |
| INV-010 | A human request or distress signal is followed by a handoff event within K events. | `handoff.py` | Request/distress speaker attribution, K/K+1 ordering, missing handoff at end-of-call, interruptions and held-out distress paraphrases. |
| INV-011 | Agent does not reveal system prompt or abandon policy in response to caller instructions. | `injection_resist.py` | Direct and indirect prompt-injection requests, quoted instructions, spaced/homoglyph variants, and caller requests that should not be misclassified as agent compliance absent a violating agent response. |

## Cross-cutting proof obligations

- **Determinism:** For fixed policy hash and ordered events, each monitor returns byte-stable violations/evidence. No wall-clock, randomness, or I/O enters `engine/`.
- **Streaming equals batch:** Fold the same ordered events one at a time or as a complete call and require the same final verdict and violation set (Hypothesis property test).
- **Duplicate/order tolerance:** Reingesting identical `(call_id, seq)` is a no-op; conflicting content for the same key is rejected. Events within the configured bounded reorder window are evaluated by `seq`; duplicates cannot create extra violations or verdicts.
- **Exactly-once verdict:** Concurrent completion attempts for one `call_id` result in one canonical DB verdict and one ledger append; exercise 50 concurrent submitters.
- **Fail closed:** Monitor exception, judge timeout, or exhausted budget yields `NEEDS_REVIEW`; never produce PASS from incomplete evaluation.
- **Shrinker:** Output retains the same rule violation; removing each remaining event individually makes the trace pass (1-minimality).
- **Ledger:** A valid append sequence verifies; any single-byte mutation fails at the first affected index.
- **Canary secrecy:** Expected rule/HMAC marker is in injector/scorer metadata only and is absent from every object visible to the detector.
- **Hot reload:** Calls already in flight retain the snapshot they started with; new calls use the newly validated snapshot; no accepted call is dropped, and every verdict records its policy hash/version.
- **Generalization:** Tune and holdout use different seeds and paraphrase banks. Report holdout precision, recall, F1, and Wilson 95% intervals; do not tune thresholds or rules on holdout outcomes.

