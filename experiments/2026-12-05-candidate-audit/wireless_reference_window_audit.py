"""Exact, synthetic audit of reference-bridge timing; no RF data or learned policy.

Eight equally likely single-slot A/B overlap windows; at most two additional
A-B-A probes (three TRN fields each). Common current-A monitoring costs eight
fields and is shared by all policies. A disappears after the overlap, so an
unobserved window cannot be recovered later. The target path stays visible.
All probes share the same ideal phase estimator; this script only audits access
to the bridge observation. Cues, when present, are measured before the probe in
the same slot; the slot is assumed long enough for monitoring and all three TRNs.
"""

from fractions import Fraction as F
from functools import lru_cache
from itertools import combinations, product
from pathlib import Path
import json

HORIZON = 8
PROBE_BUDGET = 2


def exact_hit_probability(schedule):
    return F(sum(u in schedule for u in range(HORIZON)), HORIZON)


def optimal_causal(cue_hit, cue_false):
    """Finite-horizon Bayes DP, conditioned on A still being available.

    The DP knows the declared cue likelihoods and prior, never the actual U.
    Failure to bridge at U terminates that world when A vanishes. All other
    worlds continue. A cue outside U is a false positive. SNR cue measurement
    is charged in the common monitoring stream, rather than supplied by oracle.
    """
    @lru_cache(None)
    def value(t, budget):
        if t == HORIZON or budget == 0:
            return F(0)
        current = F(1, HORIZON - t)
        total = F(0)
        for positive in (False, True):
            p_now = cue_hit if positive else 1 - cue_hit
            p_future = cue_false if positive else 1 - cue_false
            mass = current * p_now + (1 - current) * p_future
            if mass == 0:
                continue
            posterior_now = current * p_now / mass
            probe = posterior_now + (1 - posterior_now) * value(t + 1, budget - 1)
            skip = (1 - posterior_now) * value(t + 1, budget)
            total += mass * max(probe, skip)
        return total
    return value(0, PROBE_BUDGET)


def threshold_causal(cue_hit, cue_false):
    """Existing-style quality trigger: probe positive cues; exhaust budget at end.

    A reserved probe is used when the remaining horizon equals the remaining
    budget. This avoids handicapping the quality baseline by wasting its budget.
    """
    @lru_cache(None)
    def value(t, budget):
        if t == HORIZON or budget == 0:
            return F(0)
        current = F(1, HORIZON - t)
        total = F(0)
        for positive in (False, True):
            p_now = cue_hit if positive else 1 - cue_hit
            p_future = cue_false if positive else 1 - cue_false
            probe = positive or HORIZON - t <= budget
            if probe:
                total += current * p_now + (1 - current) * p_future * value(t + 1, budget - 1)
            else:
                total += (1 - current) * p_future * value(t + 1, budget)
        return total
    return value(0, PROBE_BUDGET)


def pair(x):
    return {"exact": str(x), "probability": float(x)}


def enumerate_threshold(cue_hit, cue_false):
    """Independent trace enumeration validates the recurrence on 8 * 2**8 worlds."""
    success = F(0)
    total_mass = F(0)
    for u in range(HORIZON):
        for cues in product((False, True), repeat=HORIZON):
            mass = F(1, HORIZON)
            for t, positive in enumerate(cues):
                p = cue_hit if t == u else cue_false
                mass *= p if positive else 1 - p
            total_mass += mass
            budget = PROBE_BUDGET
            hit = False
            for t in range(HORIZON):
                if t > u or budget == 0:  # A has disappeared, or budget is exhausted.
                    break
                # The policy sees only the current cue and its remaining budget.
                # The simulator uses u solely to determine the physical outcome.
                if cues[t] or HORIZON - t <= budget:
                    budget -= 1
                    if t == u:
                        hit = True
                        break
            if hit:
                success += mass
    assert total_mass == 1
    return success


def main():
    schedules = [s for k in range(PROBE_BUDGET + 1)
                 for s in combinations(range(HORIZON), k)]
    best_any = max(map(exact_hit_probability, schedules))
    periodic = []
    for period in range(1, HORIZON + 1):
        for offset in range(period):
            s = tuple(range(offset, HORIZON, period))
            if len(s) <= PROBE_BUDGET:
                periodic.append((exact_hit_probability(s), period, offset, s))
    best_periodic = max(x[0] for x in periodic)
    best_periodic_choices = [dict(period=p, offset=o, slots=list(s))
                             for score, p, o, s in periodic if score == best_periodic]
    assert len(schedules) == 37
    assert best_any == best_periodic == F(1, 4)
    uninformative = optimal_causal(F(1, 4), F(1, 4))
    assert uninformative == F(1, 4)
    perfect_dp = optimal_causal(F(1), F(0))
    perfect_threshold = threshold_causal(F(1), F(0))
    assert perfect_dp == perfect_threshold == F(1)
    noisy_dp = optimal_causal(F(3, 4), F(1, 4))
    noisy_threshold = threshold_causal(F(3, 4), F(1, 4))
    noisy_enumerated = enumerate_threshold(F(3, 4), F(1, 4))
    assert noisy_enumerated == noisy_threshold
    assert noisy_dp >= noisy_threshold > best_periodic
    # Verify what the paper's Eq. (2) actually rewards in a two-sample example.
    truth = [F(0), F(1)]
    forecasts = {"correct_transition": [F(0), F(1)],
                 "flat_average": [F(1, 2), F(1, 2)],
                 "correct_slope_wrong_offset": [F(1), F(2)]}
    loss_examples = {}
    for name, pred in forecasts.items():
        mse = sum((a - b) ** 2 for a, b in zip(truth, pred)) / 2
        delta_match = ((pred[1] - pred[0]) - (truth[1] - truth[0])) ** 2
        plain_smoothness = (pred[1] - pred[0]) ** 2
        loss_examples[name] = {"mse": float(mse), "delta_match": float(delta_match),
                               "plain_smoothness": float(plain_smoothness),
                               "paper_combined_lambda_0_1": float(mse + F(1, 10) * delta_match)}
    assert loss_examples["flat_average"]["delta_match"] == 1.0
    assert loss_examples["correct_transition"]["delta_match"] == 0.0
    result = {
        "kind": "original exact toy enumeration, not hardware or channel trace",
        "horizon": HORIZON, "overlap_width_slots": 1,
        "uniform_window_start": list(range(HORIZON)),
        "additional_probe_budget": PROBE_BUDGET, "fields_per_probe": 3,
        "common_monitoring_fields": 8, "maximum_total_fields": 14,
        "no_precursor": {"enumerated_schedules": len(schedules),
                         "best_fixed_periodic": pair(best_periodic),
                         "best_any_schedule": pair(best_any),
                         "optimal_causal_uninformative_cue": pair(uninformative),
                         "fixed_optima": best_periodic_choices},
        "perfect_measured_cue": {"hit_probability": 1, "false_positive_probability": 0,
                                 "threshold": pair(perfect_threshold),
                                 "optimal_causal_dp": pair(perfect_dp),
                                 "bridge_fields_used": 3},
        "noisy_measured_cue": {"hit_probability": 0.75, "false_positive_probability": 0.25,
                               "threshold": pair(noisy_threshold),
                               "optimal_causal_dp": pair(noisy_dp),
                               "independent_trace_enumeration": pair(noisy_enumerated),
                               "enumerated_worlds": HORIZON * 2**HORIZON},
        "future_oracle_upper_bound": pair(F(1)),
        "press2muscle_equation_2_check": loss_examples,
    }
    output = Path(__file__).with_suffix('.json')
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
