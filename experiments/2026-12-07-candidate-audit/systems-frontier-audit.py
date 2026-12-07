"""Exact audit of I25 on a tiny, original code. No NR/runtime claims.

Compare a generic sum-product trellis with an action+boundary-state parser.
Both use the same received bits, legal codewords, action and error threshold.
The trellis is compiled off-line from all 256 words; compilation is charged
separately and is not a scalable NR decoder. Standard-library only.
"""
from collections import defaultdict
from pathlib import Path
import json
import math
import random

DATA_CHECKS = ((0, 2, 4, 6), (1, 3, 5, 7), (0, 1, 2, 3),
               (2, 3, 4, 5), (4, 5, 6, 7))
CHECKS = tuple(row + (8 + i,) for i, row in enumerate(DATA_CHECKS))


def encode(m):
    return m | sum((sum((m >> j) & 1 for j in row) % 2) << (8+i)
                   for i, row in enumerate(DATA_CHECKS))


def action(m):
    return (m >> (2 + (m & 3))) & 1


def parser_state(prefix, k):
    if k < 2:
        return ('offset-prefix', prefix & ((1 << k)-1))
    target = 2 + (prefix & 3)
    if target >= k:
        return ('await-type', target)
    return ('action', (prefix >> target) & 1)


def frontier_key(prefix, k):
    # Pending parity equations retain their assigned-prefix XOR. A closed
    # check was already tested when its last bit was appended.
    syndromes = tuple(sum((prefix >> j) & 1 for j in row if j < k) % 2
                      for row in CHECKS if min(row) < k <= max(row))
    return parser_state(prefix, k), syndromes


def candidate_key(prefix, k):
    # I25's proposed sufficient state, spelled out independently.
    state = parser_state(prefix, k)
    boundary = []
    for row in CHECKS:
        seen = [j for j in row if j < k]
        unseen = [j for j in row if j >= k]
        if seen and unseen:
            parity = 0
            for j in seen:
                parity ^= (prefix >> j) & 1
            boundary.append(parity)
    return state, tuple(boundary)


def compile_trellis(words, key_fn):
    layers = []
    edges = []
    prefixes = []
    for k in range(14):
        ps = sorted({w & ((1 << k)-1) for w in words})
        prefixes.append(ps)
        groups = defaultdict(list)
        for p in ps:
            groups[key_fn(p, k)].append(p)
        layers.append(groups)
    for k in range(13):
        transitions = {}
        valid_next = set(prefixes[k+1])
        for key, members in layers[k].items():
            for bit in (0, 1):
                targets = {key_fn(p | (bit << k), k+1)
                           if p | (bit << k) in valid_next else None
                           for p in members}
                # A valid merge must preserve every possible future step.
                assert len(targets) == 1, (k, key, bit, targets)
                target = targets.pop()
                if target is not None:
                    transitions[(key, bit)] = target
        edges.append(transitions)
    return layers, edges, prefixes


def evaluate_trellis(graph, likelihoods):
    layers, edges, _ = graph
    masses = {next(iter(layers[0])): 1.0}
    for k, transitions in enumerate(edges):
        nxt = defaultdict(float)
        for (key, bit), target in transitions.items():
            nxt[target] += masses.get(key, 0.0) * likelihoods[k][bit]
        masses = nxt
    output = [0.0, 0.0]
    for key, mass in masses.items():
        output[key[0][1]] += mass
    return [v / sum(output) for v in output]


def enumerate_posterior(words, likelihoods):
    output = [0.0, 0.0]
    for m, word in enumerate(words):
        mass = math.prod(likelihoods[k][(word >> k) & 1] for k in range(13))
        output[action(m)] += mass
    return [v / sum(output) for v in output]


def audit():
    words = [encode(m) for m in range(256)]
    generic = compile_trellis(words, frontier_key)
    candidate = compile_trellis(words, candidate_key)
    assert generic == candidate
    layers, edges, prefixes = generic
    # A canonical residual function partitions prefixes by ALL their legal
    # suffixes and output actions. This is an exact minimality reference only.
    residual_counts = []
    for k, ps in enumerate(prefixes):
        groups = defaultdict(list)
        for p in ps:
            residual = tuple(sorted((w >> k, action(m)) for m, w in enumerate(words)
                                    if w & ((1 << k)-1) == p))
            groups[residual].append(p)
        residual_counts.append(len(groups))
    # Same action, different future constraints: prefix 0 and 1 at cut 6.
    # The all-zero suffix is compatible only with prefix 0.
    k, p, q = 6, 0, 1
    assert parser_state(p, k) == parser_state(q, k) == ('action', 0)
    assert frontier_key(p, k) != frontier_key(q, k)
    suffix = 0
    valid = set(words)
    assert (p | (suffix << k)) in valid
    assert (q | (suffix << k)) not in valid
    rng = random.Random(20261207)
    max_error = 0.0
    decisions = 0
    sigma, threshold, trials = 0.65, 0.99, 1000
    for _ in range(trials):
        sent = rng.randrange(256)
        y = [1-2*((words[sent] >> j) & 1) + rng.gauss(0, sigma) for j in range(13)]
        likelihoods = [[math.exp(-(v-(1-2*b))**2/(2*sigma*sigma)) for b in (0, 1)] for v in y]
        exact = enumerate_posterior(words, likelihoods)
        baseline = evaluate_trellis(generic, likelihoods)
        proposed = evaluate_trellis(candidate, likelihoods)
        error = max(abs(a-b) for a,b in zip(exact, baseline))
        max_error = max(max_error, error)
        assert error < 1e-12
        assert baseline == proposed
        assert (max(exact) >= threshold) == (max(baseline) >= threshold)
        decisions += max(baseline) >= threshold
    rows = []
    for k in range(14):
        rows.append({'cut': k, 'valid_prefixes': len(prefixes[k]),
                     'generic_frontier_states': len(layers[k]),
                     'candidate_states': len(candidate[0][k]),
                     'canonical_residual_states': residual_counts[k],
                     'edges_to_next': len(edges[k]) if k < 13 else 0})
    return {
        'scope': 'original 13-bit linear code; exact acyclic sum-product; no NR implementation or wall-clock speedup',
        'code': {'information_bits': 8, 'checks': [list(r) for r in CHECKS], 'messages': 256},
        'state_definition': 'pending parity XORs plus unresolved offset/type state, or the resolved action',
        'layers': rows,
        'same_action_counterexample': {
            'cut': 6, 'prefixes_lsb_first': ['000000', '100000'],
            'actions': [0,0], 'boundary_syndromes': [list(frontier_key(x,6)[1]) for x in (p,q)],
            'common_suffix_lsb_first': '0000000', 'suffix_legal': [True,False],
            'meaning': 'merging by action alone loses the future parity constraint; counting both prefix masses under this suffix doubles their joint likelihood when their prefix weights are equal'},
        'posterior_check': {'seed': 20261207, 'samples': trials, 'sigma': sigma,
                            'common_error_threshold': 1-threshold, 'action_ready': decisions,
                            'maximum_absolute_error_vs_enumeration': max_error,
                            'candidate_and_baseline_posteriors_identical': True},
        'costs': {'generic_online_edge_products': sum(map(len, edges)),
                  'candidate_online_edge_products': sum(map(len, candidate[1])),
                  'naive_enumeration_likelihood_products': 256*13,
                  'maximum_frontier_states': max(map(len,layers)),
                  'maximum_full_prefixes': max(map(len,prefixes)),
                  'offline_compilation': 'enumerates all 256 codewords and their prefixes; excluded from online edge count and explicitly not claimed scalable'},
        'decision': 'downgrade current construction: action+boundary-state merging exactly reproduces the generic trellis; no independent algorithmic gain in this matched audit',
    }


if __name__ == '__main__':
    result = audit()
    Path(__file__).with_suffix('.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(result, indent=2))
