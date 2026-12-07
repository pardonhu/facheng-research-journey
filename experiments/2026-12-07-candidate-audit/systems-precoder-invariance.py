"""Algebraic premise checks, not a learned receiver or NR link simulation.

Tests what a candidate precoder-invariant drift monitor can and cannot observe.
The Procrustes baseline already removes any common right-unitary coordinate
change, so invariance alone cannot constitute an algorithmic improvement.
"""
from pathlib import Path
import json
import numpy as np


def gram(a):
    return a @ a.conj().T


def procrustes_residual(a, b):
    # min_Q ||a Q - b||_F, Q^H Q = I; both matrices have the same columns.
    u, _, vh = np.linalg.svd(a.conj().T @ b)
    q = u @ vh
    return float(np.linalg.norm(a @ q - b))


def main():
    rng = np.random.default_rng(20261207)
    unitary_gram_errors, aligned_errors, raw_distances = [], [], []
    for _ in range(100):
        # Three frequency locations, two RX ports, two transmitted layers.
        a = (rng.normal(size=(6, 2)) + 1j * rng.normal(size=(6, 2))) / np.sqrt(2)
        q, _ = np.linalg.qr(rng.normal(size=(2, 2)) + 1j * rng.normal(size=(2, 2)))
        b = a @ q
        unitary_gram_errors.append(float(np.linalg.norm(gram(a) - gram(b))))
        aligned_errors.append(procrustes_residual(a, b))
        raw_distances.append(float(np.linalg.norm(a - b)))

    # A physical extra delay causes a different common phase at each frequency.
    # Per-frequency Grams lose that change; the stacked Gram retains it.
    h = np.array([[1, .4 + .2j], [.1 - .3j, .8]], dtype=complex)
    a = np.vstack([h, h, h])
    phase = np.exp(-1j * np.array([0.0, .6, 1.2]))
    b = np.vstack([p * h for p in phase])
    per_frequency_difference = max(
        float(np.linalg.norm(gram(a[2*i:2*i+2]) - gram(b[2*i:2*i+2])))
        for i in range(3)
    )
    stacked_difference = float(np.linalg.norm(gram(a) - gram(b)))

    # A rank-one precoder selects a transmit direction. It does not preserve HH^H.
    beam1 = np.array([[1.0], [0.0]])
    beam2 = np.array([[0.0], [1.0]])
    rank_one_difference = float(np.linalg.norm(gram(h @ beam1) - gram(h @ beam2)))

    result = {
        "kind": "noiseless algebraic premise test; no NR, learning, timing, or throughput experiment",
        "seed": 20261207,
        "trials": 100,
        "full_rank_unitary": {
            "max_stacked_gram_error": max(unitary_gram_errors),
            "max_ordinary_procrustes_residual": max(aligned_errors),
            "min_raw_coordinate_distance": min(raw_distances),
        },
        "physical_delay_change": {
            "max_per_frequency_gram_difference": per_frequency_difference,
            "stacked_gram_difference": stacked_difference,
            "ordinary_procrustes_residual": procrustes_residual(a, b),
        },
        "rank_one_beam_change_same_physical_channel": {
            "gram_difference": rank_one_difference,
            "conclusion": "invariance fails for changing rank-restricted precoding subspaces",
        },
        "decision": "Premise verified only for common full-rank unitary transforms; ordinary Procrustes already solves nuisance removal. No candidate algorithmic advantage established.",
    }
    assert max(unitary_gram_errors) < 1e-12
    assert max(aligned_errors) < 1e-12
    assert per_frequency_difference < 1e-12
    assert stacked_difference > 1
    assert rank_one_difference > .1
    output = Path(__file__).with_suffix('.json')
    output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
