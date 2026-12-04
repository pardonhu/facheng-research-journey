"""Reproduce a finite-frequency identifiability example, not a new protocol.

Requires Python 3 and NumPy. Run from any directory:
    python sampling-witness-check.py
Writes sampling-witness-check.json beside this script. An alternative JSON path
can be supplied with --output. Times are in seconds and frequencies in hertz.

The model is a single real sinusoid at either 40 or 60 Hz, with unknown amplitude
and phase, observed without noise at known times. Its two possible signal spaces
are spanned by [cos(2*pi*f*t), sin(2*pi*f*t)]. Rank four of the concatenated
dictionary means the spaces intersect only at the zero signal. This example
does not simulate a radio, erasures, clock errors, or an ARQ policy.
"""

import argparse
import json
from pathlib import Path

import numpy as np


FREQUENCIES_HZ = (40.0, 60.0)
RANK_TOLERANCE = 1e-10
SCHEDULES_SECONDS = {
    "periodic": [0.0, 0.02, 0.04, 0.06, 0.08, 0.1],
    "witness": [0.0, 0.0125, 0.0175, 0.06, 0.08, 0.1],
}


def dictionary(times):
    """Columns are cos(40), sin(40), cos(60), sin(60)."""
    times = np.asarray(times, dtype=float)
    return np.column_stack([
        component(2.0 * np.pi * frequency * times)
        for frequency in FREQUENCIES_HZ
        for component in (np.cos, np.sin)
    ])


def compute():
    result = {
        "frequencies_hz": list(FREQUENCIES_HZ),
        "time_unit": "seconds",
        "rank_absolute_tolerance": RANK_TOLERANCE,
        "model": "one real sinusoid, unknown amplitude and phase, known times, no noise",
        "scope": "identifiability example only; no loss, clock, or protocol simulation",
    }
    for name, times in SCHEDULES_SECONDS.items():
        matrix = dictionary(times)
        singular_values = np.linalg.svd(matrix, compute_uv=False)
        result[name] = {
            "samples": times,
            "sample_count": len(times),
            "last_sample_time": times[-1],
            "rank": int(np.count_nonzero(singular_values > RANK_TOLERANCE)),
            "singular_values": singular_values.tolist(),
        }

    periodic_matrix = dictionary(SCHEDULES_SECONDS["periodic"])
    result["periodic_alias_identity_max_absolute_error"] = float(max(
        np.max(np.abs(periodic_matrix[:, 0] - periodic_matrix[:, 2])),
        np.max(np.abs(periodic_matrix[:, 1] + periodic_matrix[:, 3])),
    ))
    assert result["periodic"]["rank"] == 2
    assert result["witness"]["rank"] == 4
    assert result["periodic"]["sample_count"] == result["witness"]["sample_count"]
    assert result["periodic"]["last_sample_time"] == result["witness"]["last_sample_time"]
    assert result["periodic_alias_identity_max_absolute_error"] < RANK_TOLERANCE
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path,
                        default=Path(__file__).with_suffix(".json"))
    args = parser.parse_args()
    result = compute()
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print("periodic: rank=2; witness: rank=4; same sample count and final time")
    print("witness minimum singular value: %.12f" % result["witness"]["singular_values"][-1])


if __name__ == "__main__":
    main()
