"""Original, small synthetic audit of I20; no paper code or measurements.

Run: python sensing_code_audit.py
All codes have four observations, unit modulus, and the same four allowed
phase states. Doppler is unknown over the full discrete-time Nyquist interval.
No noise simulation or hardware performance is inferred from these checks.
"""
from itertools import product, permutations
from pathlib import Path
import json
import numpy as np


def alias_differences(q):
    """Exact integer test: count difference can be absorbed by Doppler.

    exp(j*pi/2*d*q[n]) is a complex exponential iff both second differences
    are zero modulo 4. d=1 covers 0/1 and 1/2; d=2 covers 0/2.
    """
    curvature = np.diff(np.asarray(q, dtype=int), n=2)
    return [d for d in (1, 2) if np.all((d * curvature) % 4 == 0)]


def response(q, count, doppler, amplitude=1):
    n = np.arange(len(q))
    return amplitude * np.exp(1j * (2 * np.pi * doppler * n
                                   + count * np.pi / 2 * np.asarray(q)))


def complex_json(z):
    return [[float(x.real), float(x.imag)] for x in z]


def main():
    # A common phase shift is absorbed by the unknown complex path amplitude.
    canonical = [(0,) + t for t in product(range(4), repeat=3)]
    feasible = [q for q in canonical if not alias_differences(q)]
    permutations_all = list(permutations(range(4)))
    feasible_permutations = [q for q in permutations_all
                             if not alias_differences(q)]
    # This generic search applies the same identifiability test to all sequences;
    # it has no access to true Doppler, count, or received data.
    first_feasible = min(feasible)
    first_feasible_permutation = min(feasible_permutations)
    proposed = (0, 1, 3, 2)
    linear = (0, 1, 2, 3)

    linear_a = response(linear, 2, 0.07)
    linear_b = response(linear, 0, -0.43)
    linear_residual = float(np.max(np.abs(linear_a - linear_b)))

    # Exact unresolved-mixture counterexample for yesterday's reordered code.
    # One stationary twice-interacting path equals two direct moving paths.
    one_path = response(proposed, 2, 0.0)
    amplitudes = [(1 + 1j) / 2, (1 - 1j) / 2]
    two_paths = (response(proposed, 0, 0.25, amplitudes[0])
                 + response(proposed, 0, -0.25, amplitudes[1]))
    mixture_residual = float(np.max(np.abs(one_path - two_paths)))
    atoms = np.column_stack([response(proposed, 2, 0),
                             response(proposed, 0, 0.25),
                             response(proposed, 0, -0.25)])
    singular_values = np.linalg.svd(atoms, compute_uv=False)

    assert linear_residual < 1e-12
    assert mixture_residual < 1e-12
    assert not alias_differences(proposed)
    assert first_feasible_permutation == proposed
    assert all(abs(np.sum(np.abs(response(q, 1, 0)) ** 2) - 4) < 1e-12
               for q in canonical)

    result = {
        "purpose": "I20 same-hardware code enumeration and unresolved-path ambiguity audit",
        "assumptions": {
            "observations": 4, "phase_alphabet_radians": "0, pi/2, pi, 3*pi/2",
            "count_hypotheses": [0, 1, 2],
            "doppler_interval_cycles_per_observation": [-0.5, 0.5],
            "single_path_complex_amplitude": "unknown, constant within burst",
            "transmit_energy_per_code": 4,
            "simulation_noise": "none; exact structural checks",
            "mixture_path_count": "unknown; compare one path versus two unresolved paths"
        },
        "enumeration": {
            "canonical_sequences_with_q0_zero": len(canonical),
            "single_path_count_identifiable": len(feasible),
            "all_four_states_once_sequences": len(permutations_all),
            "all_four_states_once_identifiable": len(feasible_permutations),
            "generic_first_feasible_code_indices": first_feasible,
            "generic_first_feasible_permutation_indices": first_feasible_permutation,
            "proposed_code_indices": proposed,
            "generic_permutation_search_returns_proposed": first_feasible_permutation == proposed,
            "each_sequence": [{"q": q, "aliased_count_differences": alias_differences(q)}
                              for q in canonical]
        },
        "linear_sweep_alias": {"max_absolute_residual": linear_residual},
        "unresolved_mixture_counterexample": {
            "one_path": {"count": 2, "doppler": 0.0, "amplitude": [1.0, 0.0]},
            "two_paths": [
                {"count": 0, "doppler": 0.25, "amplitude": [0.5, 0.5]},
                {"count": 0, "doppler": -0.25, "amplitude": [0.5, -0.5]}],
            "single_path_observations": complex_json(one_path),
            "two_path_observations": complex_json(two_paths),
            "max_absolute_residual": mixture_residual,
            "observation_energy_one_path": float(np.sum(abs(one_path) ** 2)),
            "observation_energy_two_paths": float(np.sum(abs(two_paths) ** 2)),
            "sum_squared_path_amplitudes_one_path": 1.0,
            "sum_squared_path_amplitudes_two_paths": float(sum(abs(a)**2 for a in amplitudes)),
            "three_atom_matrix_rank": int(np.linalg.matrix_rank(atoms)),
            "singular_values": singular_values.tolist(),
            "interpretation": "Four samples cannot distinguish these hypotheses when path count and Dopplers are unknown. Identical additive noise preserves identical likelihoods."
        },
        "decision": "Reject reordered four-phase code as a standalone new method. A generic same-alphabet enumeration recovers it; resolved-single-path success does not establish mixed-path identification."
    }
    dest = Path(__file__).with_name("sensing_code_audit_results.json")
    dest.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"canonical_identifiable": [len(feasible), len(canonical)],
                      "permutation_identifiable": [len(feasible_permutations), len(permutations_all)],
                      "generic_first": first_feasible,
                      "generic_permutation": first_feasible_permutation,
                      "linear_alias_residual": linear_residual,
                      "mixture_residual": mixture_residual,
                      "mixture_matrix_rank": int(np.linalg.matrix_rank(atoms))}, indent=2))


if __name__ == "__main__":
    main()
