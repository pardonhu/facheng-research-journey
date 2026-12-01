"""Original finite GF(2) audit of action-restricted feedback; no project data.

This checks an algebraic identity and a counterexample. It is not a network
experiment, a reproduction of CCACK, or evidence of end-to-end speedup.
Run: python wireless_feedback.py
"""
import itertools
import json
from pathlib import Path


def basis(rows, width):
    rows = [x for x in rows if x]
    out = []
    for bit in range(width - 1, -1, -1):
        pivot = next((x for x in rows if x & (1 << bit)), None)
        if pivot is None:
            continue
        rows.remove(pivot)
        rows = [x ^ pivot if x & (1 << bit) else x for x in rows]
        out = [x ^ pivot if x & (1 << bit) else x for x in out]
        out.append(pivot)
    return tuple(sorted(out, reverse=True))


def rank(rows, width):
    return len(basis(rows, width))


def null_basis(rows, width):
    return basis((x for x in range(1 << width)
                  if all((x & a).bit_count() % 2 == 0 for a in rows)), width)


def feedback(rows, menu, width):
    # N is a basis of the orthogonal complement of the received row space.
    # Each row below is one row of N C; candidate j is column j of C.
    projected = [sum((((n & c).bit_count() & 1) << j)
                     for j, c in enumerate(menu))
                 for n in null_basis(rows, width)]
    return basis(projected, len(menu))


def direct_gain(rows, menu, mask, width):
    return rank(list(rows) + [c for j, c in enumerate(menu) if mask >> j & 1], width) - len(rows)


def projected_gain(projected, mask, menu_size):
    return rank([row & mask for row in projected], menu_size)


def subspaces(width):
    found = {()}
    frontier = [()]
    while frontier:
        a = frontier.pop()
        for x in range(1, 1 << width):
            b = basis(a + (x,), width)
            if b not in found:
                found.add(b)
                frontier.append(b)
    return sorted(found, key=lambda x: (len(x), x))


def select_batch(states, menu, width, representation):
    masks = sorted(range(1 << len(menu)), key=lambda m: (m.bit_count(), m))
    for mask in masks:
        succeeds = True
        for rows in states:
            deficit = width - len(rows)
            if representation == 'full':
                gain = direct_gain(rows, menu, mask, width)
            elif representation == 'projection':
                gain = projected_gain(feedback(rows, menu, width), mask, len(menu))
            else:
                # Deliberately incorrect baseline: treats individually useful
                # candidates as if their gains could always be added.
                gain = sum(direct_gain(rows, menu, 1 << j, width)
                           for j in range(len(menu)) if mask >> j & 1)
            if gain < deficit:
                succeeds = False
                break
        if succeeds:
            return mask
    return None


def run():
    width = 4
    # Two states: same rank, no decoded original packet, same single-packet
    # innovation bits, different joint gain for the pair x1, x2.
    menu = [0b1000, 0b0100]
    states = [basis([0b1100, 0b0011], width),
              basis([0b0011, 0b1110], width)]
    counterexample = []
    for rows in states:
        counterexample.append({
            'received_rows': [f'{x:04b}' for x in rows],
            'rank': len(rows),
            'decoded_original_indices': [j + 1 for j in range(width)
                                         if direct_gain(rows, [1 << (width - j - 1)], 1, width) == 0],
            'single_packet_innovation': [direct_gain(rows, menu, 1 << j, width) for j in range(2)],
            'joint_rank_gain': direct_gain(rows, menu, 3, width),
            'projected_feedback_rows': [f'{x:02b}' for x in feedback(rows, menu, width)],
        })
    all_spaces = subspaces(width)
    checks = mismatches = 0
    # Exhaust all 3-column menus with distinct nonzero binary coefficients,
    # all receiver subspaces, and all subsets received from each menu.
    for menu3 in itertools.combinations(range(1, 1 << width), 3):
        for rows in all_spaces:
            projected = feedback(rows, menu3, width)
            for mask in range(8):
                checks += 1
                mismatches += (direct_gain(rows, menu3, mask, width) !=
                               projected_gain(projected, mask, 3))
    fixed_menu = [0b1000, 0b0100, 0b0010]
    decision_checks = decision_mismatches = bitmap_false_certificates = 0
    bitmap_unnecessary_packets = 0
    for pair in itertools.product(all_spaces, repeat=2):
        full = select_batch(pair, fixed_menu, width, 'full')
        projected = select_batch(pair, fixed_menu, width, 'projection')
        naive = select_batch(pair, fixed_menu, width, 'bitmap')
        decision_checks += 1
        decision_mismatches += full != projected
        if naive is not None and any(direct_gain(a, fixed_menu, naive, width) < width - len(a) for a in pair):
            bitmap_false_certificates += 1
        if full is not None and naive is not None and naive.bit_count() > full.bit_count():
            bitmap_unnecessary_packets += 1
    assert len(all_spaces) == 67
    assert mismatches == decision_mismatches == 0
    assert [x['joint_rank_gain'] for x in counterexample] == [1, 2]
    result = {
        'scope': 'Original exact GF(2) finite enumeration, no radio or timing claims',
        'counterexample_menu': ['1000', '0100'],
        'counterexample': counterexample,
        'width': width,
        'receiver_subspaces': len(all_spaces),
        'distinct_three_candidate_menus': 455,
        'subset_rank_checks': checks,
        'subset_rank_mismatches': mismatches,
        'two_receiver_fixed_menu_decision_checks': decision_checks,
        'two_receiver_full_vs_projection_mismatches': decision_mismatches,
        'naive_additive_single_bit_false_completion_certificates': bitmap_false_certificates,
        'naive_additive_single_bit_unnecessary_packet_cases': bitmap_unnecessary_packets,
        'interpretation': 'Projection preserves exact batch ranks within the announced menu. This establishes neither novelty nor superiority over systematic MDS with rank feedback.',
    }
    path = Path(__file__).with_suffix('.json')
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    run()
