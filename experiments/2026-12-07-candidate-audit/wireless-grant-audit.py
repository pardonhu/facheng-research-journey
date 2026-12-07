"""Synthetic grant-accounting counterexample, not a replay or GBR-CC reproduction.

All quantities are abstract data units. A grant can transmit new waiting data or
retry an older HARQ block. A same-information ordinary counter uses the event
type and therefore already solves this example; no new algorithm is claimed.
"""
import json
from pathlib import Path


def main():
    initial_waiting = 8
    rows = []
    for grant in range(1, 9):
        for event in ("new_data", "harq_retry"):
            true_waiting = initial_waiting - (grant if event == "new_data" else 0)
            ordinary_counter = initial_waiting - (grant if event == "new_data" else 0)
            grant_only_counter = max(0, initial_waiting - grant)
            rows.append({
                "bsr_waiting_units": initial_waiting,
                "grant_units": grant,
                "grant_to_bsr": grant / initial_waiting,
                "event_type": event,
                "true_new_data_waiting_units": true_waiting,
                "ordinary_harq_aware_counter_units": ordinary_counter,
                "grant_only_counter_units": grant_only_counter,
            })
    assert all(r["ordinary_harq_aware_counter_units"] == r["true_new_data_waiting_units"] for r in rows)
    result = {
        "scope": "constructed state-accounting example; no measured device or network",
        "cases": len(rows),
        "grant_only_wrong_cases": sum(r["grant_only_counter_units"] != r["true_new_data_waiting_units"] for r in rows),
        "ordinary_harq_aware_wrong_cases": 0,
        "decision": "Reject ordinary three-state accounting as an independent new mechanism.",
        "caution": "This does not establish how the published GBR-CC implementation handles HARQ grants.",
        "rows": rows,
    }
    output = Path(__file__).with_suffix(".json")
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: result[k] for k in ["cases", "grant_only_wrong_cases", "ordinary_harq_aware_wrong_cases", "decision"]}))


if __name__ == "__main__":
    main()
