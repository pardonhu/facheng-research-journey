"""Finite rejection test for feedback-dependent sampling protection.

This is an idealized two-node model, not a hardware experiment. Each node has
six timestamped samples of a nonzero 40 or 60 Hz sinusoid with unknown local
amplitude/phase. Each radio packet can hold all six records from one node;
buffers retain them until ACK. Quiet slots and radio slots are disjoint.

We enumerate the best-conditioned fixed six-slot sampling set before the radio
suffix, and every erasure mask of weight <= e for e=1,2. Ordinary selective ARQ
attains complete delivery and the universal 2+e packet-attempt lower bound.
Feedback-driven sampling cannot improve these two objectives in this model.
No global optimality for conditioning, mean latency, or other models is claimed.

Python 3 + NumPy. Writes JSON next to the script (or --output path).
"""

import argparse
from functools import lru_cache
from itertools import combinations, product
import json
from pathlib import Path

import numpy as np


SLOT_MS = 8
SLOTS = 12  # 96 ms, within a 100 ms deadline
SAMPLES_PER_NODE = 6
FREQUENCIES_HZ = (40, 60)
TOL = 1e-10


def dictionary(sample_slots):
    times = (np.asarray(sample_slots) + 0.5) * SLOT_MS / 1000
    return np.column_stack([
        func(2 * np.pi * freq * times)
        for freq in FREQUENCIES_HZ for func in (np.cos, np.sin)
    ])


def best_fixed_samples(radio_slots):
    choices = []
    for sample_slots in combinations(range(SLOTS - radio_slots), SAMPLES_PER_NODE):
        sv = np.linalg.svd(dictionary(sample_slots), compute_uv=False)
        choices.append((float(sv[-1]), sample_slots, sv))
    # Deterministic tie handling on almost-equal floating point values.
    choices.sort(key=lambda x: (-round(x[0], 12), x[1]))
    score, sample_slots, sv = choices[0]
    return {
        "fixed_schedules_enumerated": len(choices),
        "sample_slots_zero_based": list(sample_slots),
        "sample_times_ms": [(i + 0.5) * SLOT_MS for i in sample_slots],
        "singular_values": sv.tolist(),
        "rank": int(sum(sv > TOL)),
        "minimum_singular_value": score,
    }


def loss_masks(length, budget):
    return [mask for mask in product((0, 1), repeat=length) if sum(mask) <= budget]


def selective_arq(mask):
    received = set()
    trace = []
    for lost in mask:
        if len(received) == 2:
            break
        node = min({0, 1} - received)
        trace.append({"node": node, "erased": bool(lost)})
        if not lost:
            received.add(node)
    return len(received) == 2, trace


@lru_cache(None)
def adaptive_radio_feasible(delivered_mask, erasures_left, attempts_left):
    """Minimax DP over all causal node choices, ACKs, and allowed losses."""
    if delivered_mask == 3:
        return True
    if attempts_left == 0:
        return False
    for node in (0, 1):
        success = adaptive_radio_feasible(
            delivered_mask | (1 << node), erasures_left, attempts_left - 1
        )
        loss = erasures_left == 0 or adaptive_radio_feasible(
            delivered_mask, erasures_left - 1, attempts_left - 1
        )
        if success and loss:
            return True
    return False


def run_case(erasures):
    budget = 2 + erasures
    sampling = best_fixed_samples(budget)
    masks = loss_masks(budget, erasures)
    rows = []
    for mask in masks:
        ok, trace = selective_arq(mask)
        # A loss mask describes potential attempts; unused suffixes are ignored.
        rows.append({"potential_loss_mask": list(mask), "success": ok,
                     "actual_attempts": len(trace), "trace": trace,
                     "completion_ms": (SLOTS - budget + len(trace)) * SLOT_MS})
    # One source block per node: a source-local (n,1) erasure code provides the
    # same success condition as repeating that block. Exhaust all allocations.
    open_loop = []
    for sequence in product((0, 1), repeat=budget):
        successes = sum(
            len({node for node, erased in zip(sequence, mask) if not erased}) == 2
            for mask in masks
        )
        open_loop.append((successes, sequence))
    best_count, best_sequence = max(open_loop, key=lambda x: (x[0], tuple(-i for i in x[1])))
    dp_minimum = next(n for n in range(1, budget + 1)
                      if adaptive_radio_feasible(0, erasures, n))
    assert sampling["rank"] == 4
    assert all(row["success"] for row in rows)
    assert max(row["actual_attempts"] for row in rows) == budget == dp_minimum
    assert max(row["completion_ms"] for row in rows) <= 100
    return {
        "global_erasure_budget": erasures,
        "protected_quiet_slot_duration_ms": SLOT_MS * SAMPLES_PER_NODE,
        "total_nonradio_duration_within_96ms_ms": SLOT_MS * (SLOTS - budget),
        "radio_attempt_limit": budget,
        "radio_duration_limit_ms": SLOT_MS * budget,
        "fixed_sampling": sampling,
        "potential_loss_masks_enumerated": len(masks),
        "fixed_sampling_selective_arq_successes": len(rows),
        "best_open_loop_source_local_fec_successes": best_count,
        "best_open_loop_source_sequence": list(best_sequence),
        "open_loop_sequences_enumerated": len(open_loop),
        "causal_radio_dp_minimum_attempts": dp_minimum,
        "universal_attempt_lower_bound": 2 + erasures,
        "joint_policy_upper_bound_on_success_fraction": 1,
        "branches": rows,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(__file__).with_suffix(".json"))
    args = parser.parse_args()
    result = {
        "status": "reject current feedback-sampling construction in this finite model",
        "model": {
            "nodes": 2, "samples_per_node": SAMPLES_PER_NODE,
            "frequencies_hz": FREQUENCIES_HZ, "deadline_ms": 100,
            "slot_ms": SLOT_MS, "slots": SLOTS,
            "one_global_quiet_slot_samples_both_nodes": True,
            "radio_slot_includes_data_ack_guard": True,
            "ack_errors": False, "retained_sample_records_per_node": 6,
            "packet_capacity_sample_records": 6,
            "radio_sample_overlap": False,
            "noise_clock_error_and_adc_hardware": "not modeled or measured",
            "objective": "deliver both complete six-sample blocks by deadline; rank 4 at each node",
        },
        "cases": [run_case(1), run_case(2)],
        "proof": "Each independent node must contribute a received packet; an adversary can erase e attempts. Thus any policy needs >=2+e attempts in the worst case. Fixed identifiable samples plus selective ARQ attain this bound while delivering every block.",
        "scope": "Fixed sampling optimized only within the sample-first grid family. Complete-delivery feasibility and worst-case attempt count match universal bounds. Conditioning and average latency are not globally optimized.",
    }
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    for case in result["cases"]:
        print(json.dumps({k: case[k] for k in ["global_erasure_budget", "fixed_sampling", "potential_loss_masks_enumerated", "causal_radio_dp_minimum_attempts"]}))


if __name__ == "__main__":
    main()
