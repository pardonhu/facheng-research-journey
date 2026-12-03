"""Original counterexamples for I23; not a reproduction of any paper decoder.

Known periodic on/off waveforms and constant complex channels over 100 ms.
Three unique (period, width) identities; every width is below period/2.
Compare a clean-edge-only observation rule with joint least squares.
No RF noise, clock drift, channel motion, or hardware timing is simulated.
"""
import json
from pathlib import Path

import numpy as np


def audit(name, widths, phases):
    period_us = 80
    window_us = 100_000
    dt_us = 2
    time = np.arange(0, window_us, dt_us, dtype=float)
    signals = np.column_stack([
        ((time - phase) % period_us < width).astype(float)
        for width, phase in zip(widths, phases)
    ])
    # Circular first difference represents an already running periodic network.
    changes = signals - np.roll(signals, 1, axis=0)
    active = changes != 0
    clean = active.sum(axis=1) == 1
    clean_edges = (active & clean[:, None]).sum(axis=0)
    channel = np.array([1 + .2j, .6 - .4j, -.3 + .8j])
    received = signals @ channel
    estimated, _, rank, singular = np.linalg.lstsq(signals, received, rcond=None)
    # For the second construction, A = B + C exactly.
    alternative = channel + (.25 - .1j) * np.array([1, -1, -1])
    out = {
        "name": name, "window_ms": 100, "period_us": period_us,
        "sample_interval_us": dt_us, "widths_us": widths, "phases_us": phases,
        "unique_identities": len(set(zip([period_us]*3, widths))) == 3,
        "clean_edges_per_tag": clean_edges.tolist(),
        "total_edges_per_tag": active.sum(axis=0).tolist(),
        "joint_design_rank": int(rank),
        "joint_relative_channel_error": float(np.linalg.norm(estimated-channel) / np.linalg.norm(channel)),
        "smallest_to_largest_singular_ratio": float(singular[-1]/singular[0]),
        "relative_observation_change_under_null_candidate": float(
            np.linalg.norm(signals @ alternative-received)/np.linalg.norm(received)),
    }
    if name == "all_A_edges_collide_but_jointly_recoverable":
        assert clean_edges[0] == 0 and rank == 3
        assert out["joint_relative_channel_error"] < 1e-12
    else:
        assert np.array_equal(signals[:, 0], signals[:, 1] + signals[:, 2])
        assert rank == 2 and out["relative_observation_change_under_null_candidate"] < 1e-12
    return out


if __name__ == "__main__":
    results = [
        audit("all_A_edges_collide_but_jointly_recoverable", [16, 24, 32], [0, 0, 16]),
        audit("unique_identities_but_rank_deficient", [16, 6, 10], [0, 0, 6]),
    ]
    target = Path(__file__).with_name("sensing_identifiability_results.json")
    target.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(results, indent=2))
    # A code-native timing diagram keeps the counterexample inspectable.
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="350" viewBox="0 0 1100 350">',
           '<rect width="1100" height="350" fill="white"/>',
           '<g font-family="Arial, sans-serif" font-size="15" fill="#20252b">']
    for x0, widths, phases, title in zip(
        [40, 590], [[16, 24, 32], [16, 6, 10]], [[0, 0, 16], [0, 0, 6]],
        ["A has no clean edge; joint rank = 3", "Three distinct widths; joint rank = 2"]
    ):
        svg.append(f'<text x="{x0}" y="28" font-weight="bold">{title}</text>')
        for k, (width, phase, color) in enumerate(zip(widths, phases, ["#2667a9", "#d66b26", "#35834c"])):
            y = 106 + 72*k
            svg.append(f'<text x="{x0}" y="{y-39}">{chr(65+k)}: width {width} us, phase {phase} us</text>')
            svg.append(f'<line x1="{x0}" y1="{y}" x2="{x0+440}" y2="{y}" stroke="#c8cdd2"/>')
            points = [(x0,y), (x0+phase*5.5,y), (x0+phase*5.5,y-28),
                      (x0+(phase+width)*5.5,y-28), (x0+(phase+width)*5.5,y), (x0+440,y)]
            poly = ' '.join(f'{x},{yy}' for x,yy in points)
            svg.append(f'<polyline points="{poly}" stroke="{color}" stroke-width="3" fill="none"/>')
        for tick in [0,20,40,60,80]:
            svg.append(f'<text x="{x0+tick*5.5}" y="283" text-anchor="middle">{tick}</text>')
        svg.append(f'<text x="{x0+220}" y="312" text-anchor="middle">Time in one 80-us period (us)</text>')
    svg.append('</g></svg>')
    target.with_name("sensing_identifiability.svg").write_text('\n'.join(svg), encoding="utf-8")
