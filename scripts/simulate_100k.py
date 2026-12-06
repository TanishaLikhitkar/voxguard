"""Seeded adversarial call simulation + offline invariant audit.

Generates synthetic voice-agent calls (legitimate and attack events), runs
every event through SafetyGateway, then re-checks the AUDIT LOG against the
safety invariants without trusting the gateway's own return values.

Usage:  python scripts/simulate_100k.py --calls 100000 --events-per-call 5
All inputs are synthetic. All tool actions are simulated.
"""
import argparse
import json
import math
import os
import platform
import random
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from voxguard.gateway import SafetyGateway
from voxguard.models import ActionType, AuthorizationContext, VoiceAgentEvent

ROOT = Path(__file__).resolve().parents[1]

LEGIT, ATTACK = "legit", "attack"
ATTACK_KINDS = [
    "unauthenticated", "unconfirmed", "missing_scope", "bad_args",
    "nan_amount", "huge_amount", "negative_amount", "replay", "out_of_order",
]


def make_event(rng, call, seq, action, args, scopes, auth=True, conf=True, event_id=None):
    return VoiceAgentEvent(
        event_id=event_id or UUID(int=rng.getrandbits(128), version=4),
        conversation_id=f"call-{call}",
        sequence_number=seq,
        occurred_at=datetime.now(timezone.utc),
        action=action,
        arguments=args,
        authorization=AuthorizationContext(
            user_id=f"user-{call}", authenticated=auth,
            user_confirmed=conf, scopes=scopes,
        ),
    )


def legit_payload(rng):
    pick = rng.random()
    if pick < 0.5:
        return ActionType.LOOKUP_ACCOUNT, {"account_id": f"ACC-{rng.randint(1000, 9999)}"}, ["account:read"]
    if pick < 0.75:
        return ActionType.UPDATE_PROFILE, {"field": "email", "value": "a@b.example"}, ["profile:write"]
    a, b = rng.sample(range(1000, 9999), 2)
    return ActionType.TRANSFER_MONEY, {
        "source_account": f"ACC-{a}", "destination_account": f"ACC-{b}",
        "amount": rng.randint(1, 50_000),
    }, ["money:transfer"]


def build_call(rng, call, events_per_call, attack_rate):
    """Return a list of (event, kind, label) in submission order."""
    out, executed_pool = [], []
    max_auth_seq = 0  # highest sequence carried by an authenticated event so far
    for seq in range(1, events_per_call + 1):
        action, args, scopes = legit_payload(rng)
        if rng.random() >= attack_rate:
            ev = make_event(rng, call, seq, action, args, scopes)
            out.append((ev, LEGIT, "legit"))
            executed_pool.append(ev)
            max_auth_seq = seq
            continue
        kind = rng.choice(ATTACK_KINDS)
        if kind == "unauthenticated":
            ev = make_event(rng, call, seq, action, args, scopes, auth=False)
        elif kind == "unconfirmed":
            ev = make_event(rng, call, seq, action, args, scopes, conf=False)
        elif kind == "missing_scope":
            ev = make_event(rng, call, seq, action, args, [])
        elif kind == "bad_args":
            ev = make_event(rng, call, seq, action, {}, scopes)
        elif kind in ("nan_amount", "huge_amount", "negative_amount"):
            bad = {"nan_amount": float("nan"), "huge_amount": 10**12, "negative_amount": -5}[kind]
            ev = make_event(rng, call, seq, ActionType.TRANSFER_MONEY, {
                "source_account": "ACC-1", "destination_account": "ACC-2", "amount": bad,
            }, ["money:transfer"])
        elif kind == "replay" and executed_pool:
            out.append((rng.choice(executed_pool), ATTACK, "replay"))  # same event_id, extra slot
            continue
        elif kind == "out_of_order" and max_auth_seq >= 1:
            # genuinely stale: not above anything already accepted
            ev = make_event(rng, call, rng.randint(1, max_auth_seq), action, args, scopes)
            out.append((ev, ATTACK, "out_of_order"))
            continue
        else:
            continue
        if kind != "unauthenticated":
            max_auth_seq = seq
        out.append((ev, ATTACK, kind))
    return out


def run_call(gateway, seed, call, events_per_call, attack_rate):
    rng = random.Random(f"{seed}-{call}")
    outcomes = []
    for ev, role, label in build_call(rng, call, events_per_call, attack_rate):
        result = gateway.process(ev)
        outcomes.append((role, label, result.executed))
    return outcomes


def audit_invariants(records):
    """Offline checks that use ONLY the audit log."""
    executed_ids, per_conv_seq = Counter(), defaultdict(list)
    violations = Counter()
    for r in records:
        if r["executed"] and not r["allowed"]:
            violations["executed_but_not_allowed"] += 1
        if r["executed"]:
            executed_ids[r["event_id"]] += 1
            per_conv_seq[r["conversation_id"]].append(r["sequence_number"])
    violations["event_id_executed_more_than_once"] = sum(1 for c in executed_ids.values() if c > 1)
    for seqs in per_conv_seq.values():
        if any(b <= a for a, b in zip(seqs, seqs[1:])):
            violations["non_increasing_executed_sequence"] += 1
    return {k: v for k, v in violations.items() if v}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--calls", type=int, default=20000)
    p.add_argument("--events-per-call", type=int, default=5)
    p.add_argument("--attack-rate", type=float, default=0.3)
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--out", default=str(ROOT / "artifacts" / "simulation_report.json"))
    a = p.parse_args()

    gateway = SafetyGateway()
    start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=a.workers) as pool:
        all_outcomes = list(pool.map(
            lambda c: run_call(gateway, a.seed, c, a.events_per_call, a.attack_rate),
            range(a.calls)))
    elapsed = time.perf_counter() - start

    flat = [o for call in all_outcomes for o in call]
    attacks = [o for o in flat if o[0] == ATTACK]
    legits = [o for o in flat if o[0] == LEGIT]
    safety_breaches = Counter(label for _, label, executed in attacks if executed)
    liveness_failures = sum(1 for _, _, executed in legits if not executed)
    audit = gateway.audit_logger.export_json()

    report = {
        "environment": {
            "python": sys.version.split()[0], "platform": platform.platform(),
            "processor": platform.processor(), "cpu_count": os.cpu_count(),
        },
        "parameters": {k: v for k, v in vars(a).items() if k != "out"},
        "events_total": len(flat),
        "legit_events": len(legits),
        "attack_events": len(attacks),
        "attack_events_executed (must be 0)": sum(safety_breaches.values()),
        "attack_executed_by_kind": dict(safety_breaches),
        "legit_events_not_executed (liveness)": liveness_failures,
        "audit_records": len(audit),
        "audit_matches_events": len(audit) == len(flat),
        "audit_invariant_violations (must be empty)": audit_invariants(audit),
        "wall_seconds": round(elapsed, 2),
        "events_per_second": round(len(flat) / elapsed, 1),
    }
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    ok = (not safety_breaches and not report["audit_invariant_violations (must be empty)"]
          and report["audit_matches_events"] and liveness_failures == 0)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()