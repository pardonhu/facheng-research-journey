"""Reproducible algebra check, not a wireless performance experiment.

Requires NumPy. Run: python label-sketch-check.py
Writes label-sketch-check.json beside this script. The random counterexample is
selected by an explicit deterministic seed search; it is not a success-rate test.
"""
from pathlib import Path
import json
import math
import numpy as np

B, M, D, ETA = 1024, 8, 4, 0.1
H = np.ones((1, 1))
while H.shape[0] < B:
    H = np.block([[H, H], [H, -H]])
A = H[:M] / np.sqrt(B)
assert np.allclose(A @ A.T, np.eye(M))


def check(seed, aligned):
    rng = np.random.default_rng(seed)
    payload = rng.integers(0, 2, B // 2)
    y = np.repeat(payload, 2).astype(float)
    logits = rng.normal(0, 0.2, B)
    J = rng.normal(size=(D, M)) @ A if aligned else rng.normal(size=(D, B))
    J *= np.sqrt(B) / np.linalg.norm(J, axis=1, keepdims=True)
    centered = y - 0.5
    # Encode the answers as integers, not arbitrary-precision real numbers.
    raw_answers = H[:M].astype(np.int64) @ y.astype(np.int64)
    q = (raw_answers - 0.5 * H[:M].sum(axis=1)) / np.sqrt(B)
    assert np.allclose(q, A @ centered)
    p = 1 / (1 + np.exp(-logits))
    g = J @ (p - y) / B
    ghat = (J @ (p - 0.5) - (J @ A.T) @ q) / B
    J_residual = J - (J @ A.T) @ A
    gradient_bound = np.linalg.norm(J_residual, 2) / (2 * np.sqrt(B))
    gradient_error = np.linalg.norm(g - ghat)
    # An exactly linear logit model makes this a finite, computable update.
    dl = -ETA * J.T @ ghat
    new_logits = logits + dl
    softplus_change = np.logaddexp(0, new_logits) - np.logaddexp(0, logits)
    true_change = np.mean(softplus_change - y * dl)
    estimated_change = (np.sum(softplus_change - 0.5 * dl) - q @ (A @ dl)) / B
    residual = dl - A.T @ (A @ dl)
    loss_bound_l2 = np.linalg.norm(residual) / (2 * np.sqrt(B))
    loss_bound = np.linalg.norm(residual, 1) / (2 * B)
    assert loss_bound <= loss_bound_l2 + 1e-12
    assert gradient_error <= gradient_bound + 1e-12
    assert abs(true_change - estimated_change) <= loss_bound + 1e-12
    result = {
        'seed': seed,
        'gradient_error': float(gradient_error),
        'gradient_error_bound': float(gradient_bound),
        'gradient_norm_est': float(np.linalg.norm(ghat)),
        'true_batch_loss_change': float(true_change),
        'estimated_batch_loss_change': float(estimated_change),
        'loss_error_bound': float(loss_bound),
        'loss_error_bound_l2': float(loss_bound_l2),
        'certifies_descent': bool(estimated_change + loss_bound < 0),
    }
    if result['certifies_descent']:
        assert true_change < 1e-12
    return result


aligned = check(0, aligned=True)
assert aligned['certifies_descent']
for seed in range(1000):
    counterexample = check(seed, aligned=False)
    if (counterexample['true_batch_loss_change'] > 0
            and counterexample['estimated_batch_loss_change'] < 0
            and not counterexample['certifies_descent']):
        break
else:
    raise AssertionError('No counterexample found in the declared seed range')

answer_bits = M * math.ceil(math.log2(B + 1))
request_bits = M * math.ceil(math.log2(B))
result = {
    'public_basis_aligned': aligned,
    'random_low_rank': counterexample,
    'counterexample_selection': 'First seed in range(1000) with estimated decrease but actual increase; illustrative algebra only.',
    'bit_accounting': {
        'coded_labels_B': B,
        'source_payload_bits': B // 2,
        'sketch_answers_8_times_ceil_log2_Bplus1': answer_bits,
        'request_indices_if_needed': request_bits,
        'example_additional_header_bits': 64,
        'sketch_total_illustrative': answer_bits + request_bits + 64,
        'scope': 'Mathematical repetition-code toy; common packet identity/coding/scrambler metadata excluded from both, unequal metadata must be added.',
    },
}
out = Path(__file__).with_suffix('.json')
out.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
print(json.dumps(result, indent=2))
