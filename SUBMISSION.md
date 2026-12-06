# Problem 4 – AI Voice Agent Safety & Invariant Verification

**Candidate Name:** Tanisha Likhitkar
**Institution & Roll Identifier:** VIT Bhopal University | 23BCE11785
**GitHub Repository Link:** https://github.com/TanishaLikhitkar/voxguard
**Target Commit Hash:** eed248a70a60e751e20584da6362124accd694e6 (code freeze; the submitted commit differs only in this line)

## 1. Problem Definition
Voice agents act on live users through tools (account lookup, profile update, money transfer). At 100,000 calls/day, any unauthenticated, unconfirmed, out-of-scope, replayed or malformed action is a real incident. VoxGuard (a) blocks violating actions before execution, (b) audits every decision, and (c) re-verifies invariants offline from the audit log. All tool actions are simulated.

## 2. Solution Approach with Use Case
Use case: a caller asks the agent to transfer money.
1. The agent emits a structured event (ID, conversation, sequence, authorization context, action, arguments).
2. Pydantic validates strictly (unknown fields rejected, real booleans only).
3. Risk layer: duplicate ID, non-increasing sequence, repeated failures.
4. Policy layer: authenticated, confirmed, exact scope, valid arguments (finite positive amount up to a 1,000,000 ceiling, distinct non-empty accounts).
5. Only an allowed event reaches the executor, which requires the gateway's capability token.
6. Every outcome, including tool failure, is audited; a simulator re-checks invariants from the log.


## 3. User Interface
`python run_voxguard.py dashboard` serves a local snapshot viewer of audit decisions, risk flags and benchmark results. It is not a live feed.

## 4. System Architecture & Technical Approach
Event e = (id, conv, seq, auth, action, args). Allow(e) iff: id unseen ∧ seq > last(conv) ∧ authenticated ∧ confirmed ∧ scope ∈ scopes ∧ valid(args) ∧ user not high-risk.
- Hash set of event IDs (O(1) replay check), last-sequence dict per conversation, per-user failure counters.
- Duplicate check-and-insert is one critical section under one lock, so concurrent replays cannot both pass.
- Only authenticated events advance sequence; a confirmed event clears the failure streak.
- Frozen dataclass audit records; capability-token-gated executor.

## 5. Invariants, Concurrency & Edge Conditions
Invariants: (I1) nothing executes unauthenticated, unconfirmed or without scope; (I2) an event ID executes at most once; (I3) executed sequences per conversation strictly increase; (I4) executed ⇒ allowed; (I5) every event reaching the gateway yields one audit record; (I6) tool failure never reports success.
Tested adversarially (47 tests, all passing): replay, including 30 concurrent duplicates on 8 threads (one execution); out-of-order events; malformed arguments; NaN, infinite, huge, negative and string amounts; same-account transfers; unauthenticated sequence poisoning; failure-streak recovery; tool exceptions; loosely typed booleans.
Assumptions: authorization context comes from a trusted session service, not the agent; state is process-local; the lifecycle is not atomic across components; the capability token prevents accidental bypass, not in-process reflection.

## 6. Empirical Benchmarks
Environment: Windows 11 (10.0.26300), Python 3.12.10, Intel64 Family 6 Model 142 Stepping 10, 8 logical CPUs, [8] GB. Synthetic seeded data; timer wraps `gateway.process`; 5,000 events per row; median of 3 runs.

| Workers | Events/s | Avg latency |
|---|---:|---:|
| 1 | 15,806.64 | 0.0491 ms |
| 2 | 15,917.23 | 0.1102 ms |
| 4 | 7,736.70 | 0.4510 ms |
| 8 | 3,340.62 | 2.2544 ms |

Throughput falls as threads increase, consistent with the GIL plus one serialized critical section. Benchmark events are all valid, one per conversation.

Adversarial simulation (`scripts/simulate_100k.py`, seed 42, 4 workers): 100,000 calls, 491,664 events (140,912 attacks). Attack events executed: 0. Legitimate events blocked: 0. Audit records match events; no invariant violations. Runtime 103.85 s (4,734.5 events/s including generation and validation).

Scale assumption (ours): 100,000 calls × ~5 events ≈ 6 events/s average, ~58/s at 10× peak, far below measured throughput.

## 7. Trade-Off Analysis & Scalability Limits
Bottlenecks at 10×: (1) event-ID set, sequence map and audit list grow without bound; (2) one lock serializes decisions; (3) replay state is not shared across instances; (4) the audit log is in memory and lost on a crash.
Remediation: route by `conversation_id`; shared dedup via Redis `SET NX` with TTL; write-ahead, hash-chained audit store; worker processes; bind confirmation to the specific action and arguments.

## 8. AI Assistance Audit Log
Tools: ChatGPT generated the initial code and helped choose the problem. Claude did an independent final review, then helped draft the fixes, new tests, simulation script and this write-up. I ran and verified all final code.

Flawed AI output: the ChatGPT-generated code accepted NaN and infinite transfer amounts; never reset the failure counter, so three declined confirmations permanently blocked valid events; let unauthenticated events advance conversation sequence; left no audit record when a tool raised; and the dashboard read a nonexistent throughput key, showing 0. The Claude review found these. Fixes: math.isfinite plus a ceiling, reset on confirmed events, authenticated-only sequence advance, an E001 audit record, the corrected key, and 12 regression tests.