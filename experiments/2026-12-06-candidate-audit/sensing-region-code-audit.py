"""Finite, ideal-observable audit; no RF or prototype performance claim.

Run with Python 3 (standard library only). Writes the sibling JSON.
Distance bins are independent abstract coordinates, not a measured room.
"""
import itertools
import json
import math
from pathlib import Path


def region_audit(k, width, alphabet=4):
    # Separated diagonal rectangles. A region piece has the same index on
    # both tags; all tuples are enumerated, including off-region tuples.
    pieces = [set(range(2 * width * j, 2 * width * j + width)) for j in range(k)]
    universe = range(2 * width * (k - 1) + width)
    target = {(x, y) for p in pieces for x in p for y in p}
    union = set().union(*pieces)
    naive = set(itertools.product(union, repeat=2))
    guard = max(universe) + 1
    # Add a common base range; choose tag separation so every audited tuple
    # satisfies the two-circle triangle inequalities in a half-plane.
    base_range = 2 * guard
    tag_separation = guard
    assert all(abs(x-y) < tag_separation < 2*base_range+x+y
               for x, y in itertools.product(universe, repeat=2))
    harmonics = [guard * (b + 2) for b in range(alphabet)]
    # In an ideal linear multi-tone channel, received frequency is f + d.
    # The payload codebook h_b and region-label codebook stay fixed.
    # Labels require a pilot + ceil(log2(k)) binary chips to remove unknown
    # channel phase. Perfect label recovery is an explicit oracle here.
    failures = []
    accepts = []
    for b, hb in enumerate(harmonics):
        tones = [(hb - r, label) for label, p in enumerate(pieces) for r in p]
        accepted = set()
        for x, y in itertools.product(universe, repeat=2):
            answers = []
            for bp, hp in enumerate(harmonics):
                a = {label for f, label in tones if f + x == hp}
                c = {label for f, label in tones if f + y == hp}
                if a & c:
                    answers.append(bp)
            expected = [b] if (x, y) in target else []
            if answers != expected:
                failures.append([b, x, y, answers, expected])
            if answers:
                accepted.add((x, y))
        accepts.append(len(accepted))
    f = k * width
    pilot_binary_chips = 1 + math.ceil(math.log2(k))
    # Adaptive-SC is granted one rectangle per slot. This is stronger than
    # uniform small-cell scanning, and has its width-setting cost waived.
    return {
        "pieces": k, "width_bins": width, "payload_symbols": alphabet,
        "target_tuples": len(target), "naive_union_tuples": len(naive),
        "geometric_embedding": {"base_range_units": base_range, "tag_separation_units": tag_separation, "all_tuples_triangle_feasible": True},
        "naive_outside_accepts": len(naive - target),
        "ideal_labeled_accepts_per_payload": accepts,
        "all_payload_wrong_or_outside_decodes": len(failures),
        "exhaustive_tests": alphabet * len(universe) ** 2,
        "uniform_cell_scan_slots": len(target),
        "adaptive_rectangle_scan_slots": k,
        "orthogonal_label_chips_lower_bound": k,
        "binary_label_chips_including_phase_pilot": pilot_binary_chips,
        "ideal_latency_ratio_adaptive_over_binary": k / pilot_binary_chips,
        "tones_per_tag": f,
        "equal_power_per_tone_loss_db": 10 * math.log10(f),
        "per_point_energy_relative_to_one_full_power_slot": pilot_binary_chips / f,
        "payload_harmonic_spacing_bins": guard,
        "allocated_modulation_span_bins_all_payloads": (alphabet - 1) * guard + max(universe),
        "receiver_region_configuration_bits": 0,
        "tag_region_configuration_lower_bound_bits_arbitrary_mask": math.ceil(math.log2(math.comb(len(universe) ** 2, len(target)))),
        "limitations": [
            "Perfect label detection and arbitrary complex tone synthesis are assumed.",
            "No binary-switch harmonics, intermodulation, CFO, multipath, or noise tested.",
            "Projection sets do not overlap; overlapping labels may need longer codes.",
            "Frequency guard consumes spectrum and scales with payload alphabet.",
            "Mask-description bound applies to arbitrary equally-sized masks, not this structured region.",
            "A receiver given the target region can filter locally; its update cost cannot be silently waived.",
        ],
    }


def mirror_audit():
    p = (2.0, 3.0)
    virtual = (-2.0, 3.0)
    tags = [(1.0, 0.0), (4.0, 0.0), (5.0, 5.0), (2.0, 7.0)]
    errors = []
    for q in tags:
        # Straight line virtual->tag intersects the mirror x=0.
        t = -virtual[0] / (q[0] - virtual[0])
        hit = (0.0, virtual[1] + t * (q[1] - virtual[1]))
        reflected = math.dist(p, hit) + math.dist(hit, q)
        direct_virtual = math.dist(virtual, q)
        for slope in (1e11, 2e11, 7e11):
            errors.append(abs(2 * slope * reflected / 299792458 - 2 * slope * direct_virtual / 299792458))
    return {
        "wall": "x=0", "physical_radar": p, "virtual_radar": virtual,
        "tags": tags, "tag_slope_tests": len(errors),
        "max_beat_frequency_difference_hz": max(errors),
        "conclusion": "A common planar reflection is jointly consistent for all tags and slopes; this test rejects slope-plus-multitag consistency as a complete NLoS cure.",
    }


def dynamic_region_audit(k=8, alphabet=4):
    bins = [2*i for i in range(k)]
    permutations = [list(range(k)), [(i+1) % k for i in range(k)]]
    targets = [{(bins[i], bins[p[i]]) for i in range(k)} for p in permutations]
    universe = range(max(bins)+1)
    guard = len(universe)
    tests = errors = 0
    for p, target in zip(permutations, targets):
        for b in range(alphabet):
            hb = guard*(b+2)
            tones_a = [(hb-bins[i], i) for i in range(k)]
            tones_b = [(hb-bins[p[i]], i) for i in range(k)]
            for x, y in itertools.product(universe, repeat=2):
                answers = []
                for bp in range(alphabet):
                    hp = guard*(bp+2)
                    a = {i for f, i in tones_a if f+x == hp}
                    c = {i for f, i in tones_b if f+y == hp}
                    if a & c:
                        answers.append(bp)
                errors += answers != ([b] if (x, y) in target else [])
                tests += 1
    marginals = [({x for x, y in t}, {y for x, y in t}) for t in targets]
    assert marginals[0] == marginals[1]
    assert targets[0].isdisjoint(targets[1])
    assert errors == 0
    return {
        "region_a": sorted(targets[0]), "region_b": sorted(targets[1]),
        "same_marginal_frequency_sets": marginals[0] == marginals[1],
        "intersection_size": len(targets[0] & targets[1]),
        "possible_permutation_regions": math.factorial(k),
        "exact_permutation_description_bits_lower_bound": math.ceil(math.log2(math.factorial(k))),
        "exhaustive_payload_position_tests": tests,
        "all_payload_wrong_or_outside_decodes": errors,
        "static_decoder_result": "With the same waveform and no region side information, one fixed acceptance mask cannot equal both disjoint target masks. A single fixed region can be preinstalled and may need no labels.",
        "candidate_change": "Keep tones fixed and permute the region labels on tag B; the common-label rule then changes the accepted matching without a receiver update.",
        "scope": "Ideal label-membership check and information requirement only. Other transmitter changes available to the baseline are not exhaustively optimized.",
    }


result = {
    "model": "Exhaustive ideal discrete range-bin/code-membership audit; not a hardware simulation",
    "mirror": mirror_audit(),
    "two_boxes": region_audit(2, 2),
    "eight_singleton_pieces": region_audit(8, 1),
    "dynamic_region_vs_static_many_to_one": dynamic_region_audit(),
    "decision": "Ordinary orthogonal-label concurrency has no timing gain over adaptive rectangle scanning. Binary labels leave a high-SNR hypothesis, with phase-pilot, spectrum, power, and binary-switch feasibility still unresolved.",
}
assert result["mirror"]["max_beat_frequency_difference_hz"] < 1e-8
assert result["two_boxes"]["naive_outside_accepts"] == 8
assert result["eight_singleton_pieces"]["naive_outside_accepts"] == 56
assert all(result[x]["all_payload_wrong_or_outside_decodes"] == 0 for x in ("two_boxes", "eight_singleton_pieces"))
out = Path(__file__).with_suffix(".json")
out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(result, ensure_ascii=False, indent=2))
