"""Original identifiability audit, not a reproduction of a radar or RIS paper.

Complex field y_l = a exp(j(2 pi nu l + k phi_l)); k counts visits
to ONE uniformly controlled reflector. Four equally spaced observations.
Also checks a static mixture of orders 0, 1 and 2. Requires numpy.
Run: python sensing_paths.py --output sensing_paths_results.json
"""
import argparse
import json
from pathlib import Path
import numpy as np


def model(order, doppler, phases):
    return np.exp(1j * (order * phases + 2 * np.pi * doppler * np.arange(len(phases))))


def run():
    rng = np.random.default_rng(20261201)
    orders = np.arange(3)
    codes = {
        "two_state_four_slots": np.array([0, np.pi, 0, np.pi]),
        "linear_four_state": np.arange(4) * np.pi / 2,
        "permuted_four_state": np.array([0, np.pi / 2, 3 * np.pi / 2, np.pi]),
        "fixed_random_four_phase": np.array([0.11, 0.93, 4.27, 2.56]),
    }
    a = np.array([1.0, 0.3j, 0.8])
    static = {}
    for name, phi in codes.items():
        A = np.exp(1j * phi[:, None] * orders)
        y = A @ a
        est = np.linalg.lstsq(A, y, rcond=None)[0]
        static[name] = {"rank": int(np.linalg.matrix_rank(A)),
                        "max_coefficient_error": float(np.max(np.abs(est-a)))}
    # Identical measurements for a direct echo with coefficient 1.8 and
    # a mixture of direct 1.0 plus order-2 0.8 under a +/-1 reflector.
    phi = codes["two_state_four_slots"]
    alias_static = float(np.max(np.abs(np.exp(1j*phi[:, None]*orders) @ a
                        - np.exp(1j*phi[:, None]*orders) @ np.array([1.8, .3j, 0]))))
    # Linear code cannot distinguish k=2, nu=.07 from k=0, nu=-.43.
    linear_alias = float(np.max(np.abs(model(2, .07, codes["linear_four_state"])
                         - model(0, -.43, codes["linear_four_state"]))))
    curvature = {}
    for k in orders:
        y = model(k, .137, codes["permuted_four_state"])
        z = y[0]*y[2]/(y[1]*y[1])
        curvature[str(k)] = float(np.angle(z))
    # Same information and four observations for all codes. Unknown complex
    # amplitude and unknown constant Doppler are profiled by a grid GLRT.
    # Select Doppler on the grid to isolate code identifiability, not grid error.
    grid = np.arange(256)/256 - .5
    n = 3000
    truth_k = np.tile(orders, n//3)
    truth_nu = rng.choice(grid, n)
    alpha = np.exp(1j*rng.uniform(-np.pi, np.pi, n))
    noise = (rng.normal(size=(n, 4))+1j*rng.normal(size=(n, 4)))/np.sqrt(2)
    mc = {}
    for name, phi in codes.items():
        templates = np.stack([model(k, nu, phi) for k in orders for nu in grid])
        clean = alpha[:, None]*np.exp(1j*(truth_k[:, None]*phi
                             +2*np.pi*truth_nu[:, None]*np.arange(4)))
        rows = []
        for snr_db in [0, 10, 20]:
            ys = clean+10**(-snr_db/20)*noise
            scores = np.abs(ys @ templates.conj().T)**2/4
            scores = scores.reshape(n, 3, len(grid)).max(axis=2)
            # Count every equal maximum as an unresolved tie, not a success.
            best = scores.max(axis=1)
            ties = np.isclose(scores, best[:, None], atol=1e-9, rtol=1e-9)
            resolved = ties.sum(axis=1)==1
            pred = scores.argmax(axis=1)
            rows.append({"snr_db":snr_db,
                         "unique_correct_fraction":float(np.mean(resolved & (pred==truth_k))),
                         "unresolved_fraction":float(np.mean(~resolved))})
        mc[name]=rows
    # Constant-acceleration phase beta*l^2 survives a second difference.
    # An arbitrary per-slot phase can mimic any reflection order exactly.
    phi = codes["permuted_four_state"]
    accel = {}
    for beta in [0, .1, .4]:
        yy = model(1, .137, phi)*np.exp(1j*beta*np.arange(4)**2)
        accel[str(beta)] = float(np.angle(yy[0]*yy[2]/yy[1]**2))
    arbitrary_phase_alias = float(np.max(np.abs(model(2,.137,phi)
                                   - model(0,.137,phi)*np.exp(2j*phi))))
    return {"scope":"synthetic complex-field identifiability; no hardware, ray tracing, or paper reproduction",
            "seed":20261201,"trials":n,"doppler_grid_size":len(grid),
            "static_mixture":static,"two_state_static_alias_max_error":alias_static,
            "linear_code_doppler_alias_max_error":linear_alias,
            "curvature_phase_radians":curvature,"monte_carlo":mc,
            "acceleration_phase_radians":accel,
            "arbitrary_phase_alias_max_error":arbitrary_phase_alias,
            "limits":["single resolved path for Doppler tests", "constant amplitude and coherent LO",
                      "uniform scalar reflector phase for every visit", "orders 0..2",
                      "all methods know code and Doppler range", "on-grid Doppler",
                      "random phase is a strong same-information comparator, not an ablation"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="sensing_paths_results.json")
    args = parser.parse_args()
    result = run()
    Path(args.output).write_text(json.dumps(result, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
    print(json.dumps(result, indent=2, ensure_ascii=False))
