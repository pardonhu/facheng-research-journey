"""Exact, deliberately small erasure-channel audit of parsing vs. action recovery.

This is an original 13-bit linear toy code, not 5G LDPC or a Hades replication.
Two information bits select one of four possible header locations. The selected
type bit determines an early local/deferred processing action. The other bits
are data. All 256 messages are legal. All five-position observation masks are
enumerated; observed bits are correct and all other bits are erased.

No performance speedup is inferred: exact candidate enumeration is the oracle
whose cost a practical bounded soft parser would need to beat.
"""

from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path
import json
import math
import random


def encode(message):
    b = [(message >> i) & 1 for i in range(8)]
    checks = ((0, 2, 4, 6), (1, 3, 5, 7), (0, 1, 2, 3),
              (2, 3, 4, 5), (4, 5, 6, 7))
    p = [sum(b[i] for i in row) % 2 for row in checks]
    return sum(bit << i for i, bit in enumerate(b + p))


def offset(message):
    return message & 3


def action(message):
    return (message >> (2 + offset(message))) & 1


def audit():
    words = [encode(m) for m in range(256)]
    assert len(set(words)) == 256
    counts = Counter()
    cases = {}
    for positions in combinations(range(13), 5):
        mask = sum(1 << i for i in positions)
        groups = defaultdict(list)
        for m, word in enumerate(words):
            groups[word & mask].append(m)
        for observed, candidates in groups.items():
            actions = sorted({action(m) for m in candidates})
            offsets = sorted({offset(m) for m in candidates})
            counts['nonempty_observations'] += 1
            if len(offsets) > 1:
                counts['ambiguous_offset'] += 1
                label = 'same_action' if len(actions) == 1 else 'different_actions'
                counts[label] += 1
                # Prefer an example that uses a parity observation as well.
                if label not in cases and any(i >= 8 for i in positions):
                    cases[label] = {
                        'observed_positions_zero_based': list(positions),
                        'observed_values': [(observed >> i) & 1 for i in positions],
                        'candidate_messages': candidates,
                        'possible_offsets': offsets,
                        'possible_actions': actions,
                    }
            # The conservative rule accepts only agreement across the full set.
            # Check its action against every still possible transmitted message.
            if len(actions) == 1:
                assert all(action(m) == actions[0] for m in candidates)
            elif len(offsets) > 1:
                # A single arbitrarily selected valid parse can be wrong.
                selected = action(candidates[0])
                assert any(action(m) != selected for m in candidates)
    assert counts['same_action'] > 0 and counts['different_actions'] > 0
    # Exact posterior audit under an explicit BPSK + independent AWGN model.
    # Uniform prior over all codewords, sigma=0.65; no BP approximation.
    # The comparison asks which output can meet the same posterior error bound.
    rng = random.Random(20261206)
    sigma = 0.65
    delta = 0.01
    posterior_counts = Counter()
    accepted_risk_sum = 0.0
    symbol_words = [[1 - 2 * ((word >> j) & 1) for j in range(13)] for word in words]
    for _ in range(1000):
        sent = rng.randrange(256)
        y = [v + rng.gauss(0, sigma) for v in symbol_words[sent]]
        logs = [-sum((a-b)**2 for a,b in zip(y,x)) / (2*sigma*sigma) for x in symbol_words]
        pivot = max(logs)
        weights = [math.exp(v-pivot) for v in logs]
        z = sum(weights)
        pa = [0.0, 0.0]
        ph = defaultdict(float)
        for m, w in enumerate(weights):
            pa[action(m)] += w / z
            ph[(offset(m), action(m))] += w / z
        action_ready = max(pa) >= 1-delta
        header_ready = max(ph.values()) >= 1-delta
        if action_ready:
            posterior_counts['action_ready'] += 1
            accepted_risk_sum += 1-max(pa)
            predicted = int(pa[1] > pa[0])
            posterior_counts['accepted_action_errors'] += predicted != action(sent)
        if header_ready:
            posterior_counts['header_ready'] += 1
        if action_ready and not header_ready:
            posterior_counts['action_ready_header_uncertain'] += 1
        assert not header_ready or action_ready
    return {
        'model': '13-bit original linear code; exact erasures; four possible header locations',
        'messages': 256,
        'observed_bits': 5,
        'masks': 1287,
        'counts': dict(counts),
        'examples': cases,
        'scope': 'counts and examples describe exact erasure enumeration; the separate exact_awgn_posterior block audits a noisy tiny-code model; neither establishes practical BP or runtime gain',
        'oracle_enumerations': 1287 * 256,
        'exact_awgn_posterior': {
            'seed': 20261206, 'samples': 1000, 'sigma': sigma, 'delta': delta,
            'counts': dict(posterior_counts),
            'conditional_expected_action_error': accepted_risk_sum / posterior_counts['action_ready'],
            'scope': 'exact tiny-code posterior; not a practical bound or decoder speed comparison',
        },
        'candidate_status': 'research hypothesis requiring efficient bounded parser and matched strong baselines',
    }


if __name__ == '__main__':
    result = audit()
    target = Path(__file__).with_name('systems-action-equivalence.json')
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))
