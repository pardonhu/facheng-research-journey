"""Synthetic two-copy combining audit; no radio data or deployable estimator.

z_i = exp(j epsilon_i) x + n_i, x=1, independent n_i~CN(0,1).
The residual phase distributions are specified inputs (oracle moments).
The score separates the coherent mean from phase uncertainty and noise.
It is NOT measured LoRa SER, raw waveform SNR, or a receiver implementation.
"""
import json
import math
from pathlib import Path


def score(weight, mean2):
    return (1 + weight * mean2) ** 2 / (1 + weight**2 * (2 - mean2**2))


rows = []
for mean2 in (0.0, 0.2, 0.5, 0.9, 1.0):
    weight = mean2 / (2 - mean2**2)
    # Exhaustive scalar search checks that a renamed "confidence weight"
    # offers no separate construction beyond the Rayleigh-quotient optimum.
    grid_weight = max((k / 10000 for k in range(10001)),
                      key=lambda k: score(k, mean2))
    rows.append({
        "mean_phase_phasor_second_copy": mean2,
        "raw_snr_each_copy_linear": 1.0,
        "single_copy_effective_snr_db": 0.0,
        "equal_weight_effective_snr_db": 10 * math.log10(score(1, mean2)),
        "moment_weight": weight,
        "grid_best_weight": grid_weight,
        "moment_weight_effective_snr_db": 10 * math.log10(score(weight, mean2)),
        "grid_gap_linear": score(weight, mean2) - score(grid_weight, mean2),
    })

result = {
    "data": "entirely synthetic; specified phase moments, not estimated from packets",
    "interpretation": "known-moment linear combining audit; no novel mechanism",
    "rows": rows,
    "paper_arithmetic_check": {
        "figure_13b_b2lora_over_lora": 9.64 / 3.14,
        "figure_13b_b2lora_orbit_optimized_over_lora": 8.29 / 3.14,
    },
}
out = Path(__file__).with_name("wireless_phase_moments.json")
out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(result, ensure_ascii=False, indent=2))
