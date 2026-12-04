"""Small algebra audit, not a channel simulation or hardware result.

Run: python reference_handoff_audit.py
All angles are radians. Static reference phases include the fixed beam gain.
No per-segment re-zeroing is allowed when comparing target motion.
"""
import cmath
import json
import math
from pathlib import Path


def phasor(phase):
    return cmath.exp(1j * phase)


def angle(value):
    return cmath.phase(value)


def corrected(target, reference):
    return angle(target * reference.conjugate())


alpha_a, alpha_b = 0.7, -1.1
phi_before, phi_after = 0.40, 0.45
psi_before, psi_after = 0.30, 0.90
before = corrected(phasor(phi_before + psi_before), phasor(alpha_a + psi_before))
after = corrected(phasor(phi_after + psi_after), phasor(alpha_b + psi_after))

# One packet still contains nonzero phase drift between TRN fields.
# A(-tau), B(0), A(+tau). Phase advance between the two A fields is < pi;
# otherwise coarse CFO estimation / more sampling is necessary to unwrap.
tau, cfo_hz, psi_mid = 1e-6, 30000, 0.30
omega = 2 * math.pi * cfo_hz
a_left = phasor(alpha_a + psi_mid - omega * tau)
b_mid = phasor(alpha_b + psi_mid)
a_right = phasor(alpha_a + psi_mid + omega * tau)
delta_naive = corrected(b_mid, a_left)
a_mid_phase = angle(a_left) + 0.5 * angle(a_right * a_left.conjugate())
delta_bridge = corrected(b_mid, phasor(a_mid_phase))
after_aligned = angle(phasor(after + delta_bridge))
assert abs((after_aligned - before) - (phi_after - phi_before)) < 1e-12
assert abs((delta_naive - (alpha_b - alpha_a)) - omega * tau) < 1e-12

# No overlap: observed target and reference A before; target and B after.
# World 2 adds c to phi_T and alpha_B after the switch, subtracts c from
# the unknown clock phase. B was unobserved beforehand and remains static
# within each world. All recorded complex observations are identical.
c = 0.60
world_1 = {
    "target_before": phasor(phi_before + psi_before),
    "A_before": phasor(alpha_a + psi_before),
    "target_after": phasor(phi_after + psi_after),
    "B_after": phasor(alpha_b + psi_after),
}
world_2 = {
    "target_before": phasor(phi_before + psi_before),
    "A_before": phasor(alpha_a + psi_before),
    "target_after": phasor(phi_after + c + psi_after - c),
    "B_after": phasor(alpha_b + c + psi_after - c),
}
max_observed_difference = max(abs(world_1[k] - world_2[k]) for k in world_1)
assert max_observed_difference < 1e-12
# A measurement of the old reference in the post-switch state breaks this
# ambiguity without assuming the target has stopped or moved smoothly.
extra_a_1 = phasor(alpha_a + psi_after)
extra_a_2 = phasor(alpha_a + psi_after - c)
assert abs(extra_a_1 - extra_a_2) > 0.1

result = {
    "kind": "deterministic algebra audit, no real data",
    "phase_switch": {
        "true_target_change_rad": phi_after - phi_before,
        "uncorrected_switch_change_rad": after - before,
        "bridge_relative_reference_phase_rad": delta_bridge,
        "bridge_restored_change_rad": after_aligned - before,
    },
    "within_packet_cfo": {
        "field_spacing_s": tau,
        "cfo_hz": cfo_hz,
        "naive_two_field_phase_bias_rad": delta_naive - (alpha_b - alpha_a),
        "symmetric_three_field_phase_bias_rad": delta_bridge - (alpha_b - alpha_a),
        "assumption": "linear common phase; static reference and fixed beam complex gain; local phase increment unambiguous",
    },
    "no_overlap_two_worlds": {
        "world_1_motion_rad": phi_after - phi_before,
        "world_2_motion_rad": phi_after + c - phi_before,
        "max_existing_complex_observation_difference": max_observed_difference,
        "extra_A_bridge_complex_difference": abs(extra_a_1 - extra_a_2),
    },
}
out = Path(__file__).with_suffix('.json')
out.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding='utf-8')
print(json.dumps(result, indent=2, ensure_ascii=False))
