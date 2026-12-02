"""I19: synthetic, byte-exact control-message accounting; no hardware data.

Compare a GF(2) candidate-menu projection with a 32-bit original-loss map
and systematic MDS rank-only feedback. This compares control bytes only,
not coding CPU time, total repair airtime, or actual radio frame formats.
Run with Python 3: python feedback_cost.py
"""
import itertools
import json
import math
import random
from collections import Counter
from pathlib import Path


def rref(rows, width):
    a = [v for v in rows if v]
    result = []
    for bit in range(width - 1, -1, -1):
        p = next((v for v in a if v >> bit & 1), None)
        if p is not None:
            a.remove(p)
            a = [v ^ p if v >> bit & 1 else v for v in a]
            result = [v ^ p if v >> bit & 1 else v for v in result]
            result.append(p)
    return tuple(result)


def encode(rows, width, deficit, k):
    """6-bit deficit, L-bit pivot mask, then only RREF free entries.

    Left-to-right column order is bit L-1 down to bit 0. Each row's
    leading one, the other pivot columns, and columns before its pivot
    are implicit. Pack the remaining entries without per-field padding.
    """
    b = rref(rows, width)
    pivots = [v.bit_length() - 1 for v in b]
    nonpivots = set(range(width)) - set(pivots)
    free = sum(sum(c < p for c in nonpivots) for p in pivots)
    bits = math.ceil(math.log2(k + 1)) + width + free
    return bits, math.ceil(bits / 8), len(b)


def main():
    k, receivers, header, seed = 32, 7, 12, 20261202
    rows_out = []
    for width in [4, 8]:
        rng = random.Random(seed + width)
        # C has K rows and L columns; original-only erasures select its rows.
        c = [rng.getrandbits(width) for _ in range(k)]
        for deficit in [1, 2, 4]:
            histogram, full_rank, n, bits_sum = Counter(), 0, 0, 0
            for missing in itertools.combinations(range(k), deficit):
                bits, nbytes, rank = encode([c[i] for i in missing], width, deficit, k)
                histogram[nbytes] += 1
                full_rank += rank == deficit
                bits_sum += bits
                n += 1
            mean_bytes = sum(b * count for b, count in histogram.items()) / n
            feedback = receivers * (header + mean_bytes)
            rows_out.append({
                'menu_size': width, 'deficit': deficit,
                'enumerated_original_loss_sets': n,
                'projection_payload_byte_histogram': dict(sorted(histogram.items())),
                'mean_projection_bits_before_padding': bits_sum / n,
                'mean_projection_bytes': mean_bytes,
                'all_menu_rows_sufficient_count': full_rank,
                'all_menu_rows_sufficient_fraction': full_rank / n,
                'control_bytes_7_receivers': {
                    'mds_rank_only': receivers * (header + 1),
                    'original_loss_bitmap': receivers * (header + 4),
                    'projection_static_preshared_menu': feedback,
                    'projection_32bit_seed_announcement': feedback + header + 4,
                    'projection_explicit_binary_menu_announcement': feedback + header + k * width // 8,
                },
                'control_frames_7_receivers': {
                    'mds_rank_only': receivers, 'original_loss_bitmap': receivers,
                    'projection_static_preshared_menu': receivers,
                    'projection_with_announcement': receivers + 1,
                },
            })
    report = {
        'kind': 'original synthetic control-byte audit, not measured networking performance',
        'parameters': {'K': k, 'receivers': receivers, 'assumed_common_header_bytes': header,
                       'seed': seed, 'field_of_projection': 'GF(2)',
                       'rank_deficit_bits': 6, 'bitmap_bits': 32},
        'assumptions': [
            'One frame per report; payload capacity at least 32 bytes; no loss or retransmissions.',
            'A common 12-byte accounting header is a scenario parameter, not a measured MAC format.',
            'Batch IDs, addressing, and synchronization costs are equal and included in common header.',
            'A 32-bit shared-PRNG seed is granted as the best-case changing-menu announcement.',
            'Systematic MDS has a preagreed sequence of distinct rows over a sufficiently large field.',
            'The bitmap is exact in the original-only erasure phase; mixed coded states need richer state.',
            'Receiver loss sets are enumerated; scaling their mean to 7 does not model spatial correlation.',
            'Rank-sufficiency fractions describe one seeded menu, not an optimized universal code.',
            'Repair payloads, CPU, waiting, menu adaptation, ACK retries, and RF preamble excluded.',
        ],
        'results': rows_out,
        'decision': {
            'reject': 'I19 as an independent claim of lower feedback cost than systematic MDS rank-only feedback.',
            'retain_as_component': 'Exact projected state for selecting within a restricted non-MDS menu.',
            'unresolved': 'Whether sparse computation savings exceed extra control, fallback, and repair costs.',
        },
    }
    target = Path(__file__).with_name('feedback_cost.json')
    target.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    for row in rows_out:
        print(json.dumps(row, ensure_ascii=False))


if __name__ == '__main__':
    main()
