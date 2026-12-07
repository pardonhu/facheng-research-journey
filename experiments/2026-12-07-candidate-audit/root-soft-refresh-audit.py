"""Exact small-code audit of refreshing a failed packet with a known XOR delta.

Synthetic binary linear code and BPSK/AWGN only. This tests coordinate
equivalence, not a new protocol, a deployed decoder, or a hardware speedup.
"""
import json
from pathlib import Path
import numpy as np


def main():
    rng = np.random.default_rng(2026120707)
    messages = np.arange(256)
    bits = ((messages[:, None] >> np.arange(8)) & 1).astype(np.int8)
    checks = np.array([
        [1, 1, 0, 1, 0, 0, 1, 0],
        [0, 1, 1, 0, 1, 0, 0, 1],
        [1, 0, 1, 0, 0, 1, 0, 1],
        [0, 0, 1, 1, 0, 1, 1, 0],
        [1, 0, 0, 1, 1, 0, 1, 1],
    ], dtype=np.int8)
    code = np.column_stack([bits, (bits @ checks.T) % 2])
    symbols = 1 - 2 * code
    parity_positions = np.arange(8, 13)
    max_error = 0.0
    decisions_equal = 0
    trials = 0

    def posterior(score):
        p = np.exp(score - np.max(score))
        return p / p.sum()

    for delta in (0, 1, 3, 16, 85, 255):
        flipped = 1 - 2 * code[delta]
        assert np.array_equal(code[messages ^ delta], code ^ code[delta])
        for _ in range(100):
            old = int(rng.integers(256))
            new = old ^ delta
            y_old = symbols[old] + rng.normal(0, .85, 13)
            y_extra = symbols[new, parity_positions] + rng.normal(0, .85, 5)
            # Candidate: move old channel evidence to the new-message coordinates.
            p_new = posterior((symbols @ (y_old * flipped)
                               + symbols[:, parity_positions] @ y_extra) / .85**2)
            # Strong baseline: keep old coordinates; map new parity back before IR.
            p_old = posterior((symbols @ y_old
                               + symbols[:, parity_positions]
                               @ (y_extra * flipped[parity_positions])) / .85**2)
            max_error = max(max_error, float(np.max(abs(p_new - p_old[messages ^ delta]))))
            decisions_equal += int(np.argmax(p_new) == (int(np.argmax(p_old)) ^ delta))
            trials += 1
    assert max_error < 1e-12
    assert decisions_equal == trials
    result = {
        "model": "8 information bits, 5 parity bits; known exact delta; BPSK/AWGN; uniform prior",
        "trials": trials,
        "deltas": [0, 1, 3, 16, 85, 255],
        "same_final_decision": decisions_equal,
        "max_posterior_difference": max_error,
        "conclusion": "With identical evidence and no artificial ACK wait, coordinate migration adds no decoding information over ordinary IR in old coordinates.",
        "not_tested": ["BP runtime", "uncertain delta", "source compression", "wireless hardware", "complete packet overhead"],
    }
    Path(__file__).with_suffix('.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
