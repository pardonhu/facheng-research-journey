"""Recompute two original GF(2) coding/decoding work examples.

This counts coefficient-row XORs for a fixed pivot order. It does not model
payload time, basis-maintenance time, radio reception, or full transfer latency.
No experimental hardware data is used. Run with Python 3.10 or newer.
"""

import json
from pathlib import Path


def reduce_row(value, basis):
    """Reduce one coefficient row, highest pivot first; do not change the basis."""
    count = 0
    for row in basis:
        if (value >> (row.bit_length() - 1)) & 1:
            value ^= row
            count += 1
    return value, count


def to_rref(basis):
    """Back-eliminate an existing independent row-echelon basis."""
    result = list(basis)
    maintenance_xors = 0
    for j in range(len(result) - 1, -1, -1):
        pivot = result[j].bit_length() - 1
        for i in range(j):
            if (result[i] >> pivot) & 1:
                result[i] ^= result[j]
                maintenance_xors += 1
    return result, maintenance_xors


def enumerate_common_innovative(bits, bases):
    candidates = []
    for value in range(1, 1 << bits):
        results = [reduce_row(value, b) for b in bases]
        if all(residual != 0 for residual, count in results):
            costs = [count for residual, count in results]
            candidates.append({
                "value": value,
                "bits": format(value, f"0{bits}b"),
                "weight": value.bit_count(),
                "row_xors": costs,
                "sum_row_xors": sum(costs),
                "max_row_xors": max(costs),
                "residuals": [residual for residual, count in results],
            })
    return candidates


def find(candidates, value):
    return next(item for item in candidates if item["value"] == value)


def main():
    first = [[52, 19, 13, 3, 1], [45, 20, 4, 2, 1],
             [48, 19, 15, 7, 2], [57, 16, 9, 4, 2]]
    first_rref = [to_rref(b) for b in first]
    raw_candidates = enumerate_common_innovative(6, first)
    rref_candidates = enumerate_common_innovative(6, [b for b, _ in first_rref])
    assert [c["value"] for c in raw_candidates] == [24, 26, 49, 51]
    assert find(raw_candidates, 24)["row_xors"] == [4, 2, 4, 2]
    assert find(raw_candidates, 49)["row_xors"] == [2, 2, 1, 2]
    assert find(rref_candidates, 24)["row_xors"] == [2, 1, 2, 2]
    assert find(rref_candidates, 49)["row_xors"] == [3, 3, 2, 2]

    second = [[70, 35, 18, 8], [42, 16, 1], [20, 10, 1],
              [34, 8, 6, 1], [64, 32, 8, 4, 1], [33, 16], [64, 36, 2, 1]]
    assert all(to_rref(b) == (b, 0) for b in second)
    candidates = enumerate_common_innovative(7, second)
    minimum_weight = min(c["weight"] for c in candidates)
    sparsest = [c for c in candidates if c["weight"] == minimum_weight]
    minimum_peak_with_minimum_weight = min(c["max_row_xors"] for c in sparsest)
    assert len(candidates) == 60
    assert minimum_weight == 2
    assert minimum_peak_with_minimum_weight == 2
    assert find(candidates, 80)["row_xors"] == [2, 1, 1, 0, 1, 1, 1]
    assert find(candidates, 22)["row_xors"] == [1, 1, 1, 1, 1, 1, 1]
    result = {
        "provenance": "Original constructed coefficient examples; no device measurements",
        "cost_definition": "One XOR of an existing coefficient row; fixed highest-pivot-first order",
        "limitations": [
            "No MCU timing, payload timing, feedback traffic, or radio-loss measurements",
            "Full-sequence cost and alternative decoding algorithms are not evaluated",
            "Second example produces different residuals, so later work may differ",
        ],
        "example_1_ref_advantage_removed_by_rref": {
            "source_symbols": 6,
            "bases": first,
            "rref_bases": [b for b, _ in first_rref],
            "one_time_rref_maintenance_xors": [c for _, c in first_rref],
            "all_common_innovative_ref": raw_candidates,
            "all_common_innovative_rref": rref_candidates,
        },
        "example_2_peak_difference_with_rref": {
            "source_symbols": 7,
            "bases": second,
            "all_common_innovative_count": len(candidates),
            "minimum_weight": minimum_weight,
            "minimum_peak_among_minimum_weight": minimum_peak_with_minimum_weight,
            "all_minimum_weight_candidates": sparsest,
            "selected_sparse_candidate": find(candidates, 80),
            "selected_balanced_candidate": find(candidates, 22),
        },
    }
    output = Path(__file__).with_name("systems_basis_results.json")
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Verified both examples, including the RREF counterexample and exhaustive candidate checks.")


if __name__ == "__main__":
    main()
