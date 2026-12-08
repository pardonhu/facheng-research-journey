"""Finite-state novelty audit, not a firmware or RF simulator.

Question: does adding a 'recovery intent' interpretation improve on an ordinary
self-contained retry grant carrying the same information?  The proposed
interpretation and the strong baseline receive identical grant fields.
"""
from itertools import product
import json


def old_schedule_gated(s):
    return all(s.values())


def self_contained_grant(s):
    return (s["request_heard"] and s["crc_ok"] and s["epoch_matches"]
            and s["leaf_matches"] and s["time_valid"] and s["data_available"])


def recovery_intent(s):
    # Retaining the retry intent removes the old-schedule admission gate.
    # All other checks are still required.
    for item in ("request_heard", "crc_ok", "epoch_matches", "leaf_matches",
                 "time_valid", "data_available"):
        if not s[item]:
            return False
    return True


def main():
    keys = ("request_heard", "crc_ok", "epoch_matches", "leaf_matches",
            "time_valid", "data_available", "old_schedule_received")
    cases = [dict(zip(keys, values)) for values in product((False, True), repeat=7)]
    differences = [s for s in cases if recovery_intent(s) != self_contained_grant(s)]
    weak_only = [s for s in cases if recovery_intent(s) and not old_schedule_gated(s)]
    result = {
        "model": "original Boolean admission model; no RF, timing or firmware measurement",
        "cases": len(cases),
        "old_schedule_gated_accepts": sum(map(old_schedule_gated, cases)),
        "ordinary_self_contained_accepts": sum(map(self_contained_grant, cases)),
        "recovery_intent_accepts": sum(map(recovery_intent, cases)),
        "differences_from_strong_baseline": differences,
        "improvement_cases_against_weak_gate": weak_only,
        "decision": "reject current mechanism: equal decisions under identical information",
    }
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
