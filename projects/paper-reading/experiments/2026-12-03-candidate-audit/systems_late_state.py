"""Original mechanism check; synthetic values, exact rational arithmetic.

This is a fixed-position aggregate tree, not a FiBA reproduction or a
microcontroller benchmark. It checks whether repairing an affine stream state
already follows from ordinary associative composition and linear correction.
"""
from fractions import Fraction as Q
import json
from pathlib import Path
from random import Random


def combine(left, right):
    """Apply left map, then right map; each map is h -> a*h+b."""
    al, bl = left
    ar, br = right
    return ar * al, ar * bl + br


def fold(maps):
    state = Q(0)
    for a, b in maps:
        state = a * state + b
    return state


class AggregateTree:
    def __init__(self, maps):
        assert len(maps) & (len(maps) - 1) == 0
        self.n = len(maps)
        self.values = [(Q(1), Q(0))] * (2 * self.n)
        self.values[self.n:] = maps
        for i in range(self.n - 1, 0, -1):
            self.values[i] = combine(self.values[2*i], self.values[2*i+1])

    def replace(self, i, value):
        i += self.n
        self.values[i] = value
        count = 0
        while i > 1:
            i //= 2
            self.values[i] = combine(self.values[2*i], self.values[2*i+1])
            count += 1
        return count

    def output(self):
        return self.values[1][1]


def main():
    rng = Random(1203)
    checks, mismatches, max_compositions = 0, 0, 0
    for _ in range(16):
        a = [rng.choice([Q(1, 2), Q(3, 4), Q(1)]) for _ in range(16)]
        b = [Q(rng.randrange(-9, 10)) for _ in range(16)]
        complete = list(zip(a, b))
        truth = fold(complete)
        for late in range(16):
            incomplete = complete.copy()
            incomplete[late] = (a[late], Q(0))
            before = fold(incomplete)
            tree = AggregateTree(incomplete)
            operations = tree.replace(late, complete[late])
            # a_t is unchanged and known; its suffix products can be cached.
            influence = Q(1)
            for later_a in a[late+1:]:
                influence *= later_a
            direct = before + influence * b[late]
            checks += 1
            mismatches += int(tree.output() != truth or direct != truth)
            max_compositions = max(max_compositions, operations)
    result = {
        'scope': 'synthetic exact-affine state repair; no hardware timing',
        'sequences': 16, 'length': 16, 'single_late_sample_checks': checks,
        'mismatches_against_full_recompute': mismatches,
        'tree_compositions_per_replacement': max_compositions,
        'preprocessing_excluded_from_update_count': True,
        'direct_correction_requires_fixed_known_a_and_cached_suffix_product': True,
        'claim': 'Associative repair and the fixed-linear shortcut already cover this construction.'
    }
    assert mismatches == 0
    target = Path(__file__).with_name('systems_late_state_results.json')
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
