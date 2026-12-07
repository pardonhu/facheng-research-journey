"""I26: finite-grid audit of actual binary-phase switching, not ideal tone labels.

Units: one chip has duration T=1 and N switch samples; a Fourier bin is 1/T.
Both alternatives use +/-1 reflection, the same clock and receive band.  The
candidate emits pilot+binary region IDs on K simultaneous tones.  The strong
scan baseline emits the optimum binary-phase waveform for one requested tone.
The energy comparison is a necessary link-budget check, not a BER experiment.
Run with Python 3 and numpy; results are written alongside this script.
"""
from __future__ import annotations

import itertools
import json
import math
from pathlib import Path

import numpy as np

N = 4096
SEED = 20261207
RANDOM_PHASE_TRIALS = 64
PAYLOAD_BINS = np.array([64, 128, 192, 256])
RX_BAND = (1, 256)


def codes(k):
    bits = int(math.ceil(math.log2(k)))
    return np.vstack([np.ones(k)] + [1 - 2 * ((np.arange(k) >> j) & 1) for j in range(bits)])


def waveform(k, h, shift, phase, n=N):
    tone = h - 2 * np.arange(k)
    # Spatial piece k maps to distance 2*(k+shift) at tag B.
    labels = (np.arange(k) - shift) % k
    c = codes(k)[:, labels]
    t = np.arange(n) / n
    oscillators = np.cos(2 * np.pi * tone[:, None] * t + phase[:, None])
    g = np.where(c @ oscillators >= 0, 1.0, -1.0)
    discrete_spectrum = np.fft.fft(g, axis=1) / n
    assert np.max(abs(np.sum(abs(discrete_spectrum)**2, axis=1)-1)) < 1e-12
    # Exact integral of the piecewise-constant switch waveform for these
    # harmonics: X_cont(f)=DFT(f)*sinc(f/N)*exp(-j*pi*f/N).
    signed_bins = np.fft.fftfreq(n)*n
    hold_response = np.sinc(signed_bins/n)*np.exp(-1j*np.pi*signed_bins/n)
    spectrum = discrete_spectrum*hold_response
    return g, spectrum, c, tone


def inspect(k, phase, n=N):
    all_energy, all_margin, all_band, all_target, all_spectra = [], [], [], [], []
    for h in PAYLOAD_BINS:
        for shift in (0, 1):
            g, spectrum, c, tone = waveform(k, int(h), shift, phase, n)
            z = spectrum[:, tone]
            energy = np.sum(abs(z) ** 2, axis=0)
            # Relative to the pilot, each sign is an ID bit.  >0 is the
            # noiseless decision condition; this is not a noise margin in dB.
            margin = (z[1:] * z[0].conj() * c[1:]).real
            all_energy.extend(energy.tolist())
            all_margin.extend(margin.ravel().tolist())
            all_band.extend(np.sum(abs(spectrum[:, RX_BAND[0]:RX_BAND[1]+1])**2, axis=1).tolist())
            all_target.extend(np.sum(abs(z)**2, axis=1).tolist())
            all_spectra.append((int(h), shift, spectrum))
            assert np.all(g * g == 1)
    return {
        "worst_piece_positive_bin_energy": min(all_energy),
        "best_piece_positive_bin_energy": max(all_energy),
        "minimum_signed_pilot_bit_product": min(all_margin),
        "mean_positive_receive_band_power": float(np.mean(all_band)),
        "mean_positive_target_tone_power": float(np.mean(all_target)),
    }, all_spectra


def binary_single_tone_optimum(n=N):
    # For g in {-1,+1}, max |<g,exp(-jwt)>| is attained by
    # sign(cos(wt-phi)). Search phase breakpoints for the discrete grid.
    # All requested tones are even and divide the DFT grid into a period <=N.
    powers = []
    for f in sorted(set(int(h-2*i) for h in PAYLOAD_BINS for i in range(8))):
        period = n // math.gcd(n, f)
        # The optimum over phase differs only over one sample's phase cell.
        phase = np.linspace(0, 2*np.pi/period, 33, endpoint=False)
        t = np.arange(n)/n
        basis = np.exp(-2j*np.pi*f*t)
        g = np.where(np.cos(2*np.pi*f*t[None, :]+phase[:, None]) >= 0, 1., -1.)
        powers.append(float(np.max(abs(g @ basis/n)**2)*np.sinc(f/n)**2))
    return min(powers), max(powers)


def noiseless_decisions(k, spectra):
    # Pilot-relative hard decisions with a fixed amplitude threshold.  No
    # oracle label enters the receiver.  All payload hypotheses are evaluated.
    lookup = {(h,s): z for h,s,z in spectra}
    target_min = min(float(np.min(abs(z[:, h - 2*np.arange(k)])))
                     for (h,s), z in lookup.items())
    threshold = target_min / 2

    def decode(z, distance, candidate_h):
        f = candidate_h - distance
        if not RX_BAND[0] <= f <= RX_BAND[1]:
            return None
        v = z[:, f]
        if np.min(abs(v)) < threshold:
            return None
        bits = ((v[1:] * v[0].conj()).real < 0).astype(int)
        return int(np.sum(bits * (1 << np.arange(len(bits)))))

    errors = 0
    true_accepts = 0
    false_accepts = 0
    checks = 0
    examples = []
    for h in PAYLOAD_BINS:
        for shift in (0, 1):
            a, b = lookup[(int(h),0)], lookup[(int(h),shift)]
            target = {(2*i, 2*((i+shift)%k)) for i in range(k)}
            for da, db, candidate_h in itertools.product(range(2*k-1), range(2*k-1), PAYLOAD_BINS):
                la, lb = decode(a, da, int(candidate_h)), decode(b, db, int(candidate_h))
                accept = la is not None and lb is not None and la == lb
                expected = (da,db) in target and candidate_h == h
                checks += 1
                true_accepts += int(accept and expected)
                false_accepts += int(accept and not expected)
                errors += int(accept != expected)
                if accept != expected and len(examples) < 8:
                    examples.append({"sent":int(h),"hypothesis":int(candidate_h),"shift":shift,"distance":[da,db],"labels":[la,lb],"expected":expected})
    return {"checks":checks,"errors":errors,"correct_target_accepts":true_accepts,"false_accepts":false_accepts,
            "amplitude_threshold":threshold,"error_examples":examples}


def main():
    rng = np.random.default_rng(SEED)
    baseline_min, baseline_max = binary_single_tone_optimum()
    results = []
    for k in (2,4,8):
        c = len(codes(k))
        phases = [np.zeros(k)] + [rng.uniform(0,2*np.pi,k) for _ in range(RANDOM_PHASE_TRIALS)]
        candidates = []
        for trial, p in enumerate(phases):
            stats, spectra = inspect(k,p)
            # A phase search must keep all pilot/bit decisions correct.
            if stats["minimum_signed_pilot_bit_product"] > 0:
                candidates.append((stats["worst_piece_positive_bin_energy"],trial,p,stats,spectra))
        assert candidates
        _, trial, p, stats, spectra = max(candidates, key=lambda r:r[0])
        zero, _ = inspect(k, np.zeros(k))
        finer, _ = inspect(k,p,2*N)
        e = stats["worst_piece_positive_bin_energy"]
        # Full block repetition is an explicit feasible energy-matching rule.
        repeats = int(math.ceil(baseline_min/e))
        # Scaling block observation time continuously is an optimistic lower
        # estimate, ignores noise in pilot and labels, not an implemented code.
        continuous_chips = c * baseline_min/e
        results.append({
            "K":k,"code_chips":c,"phase_trials":len(phases),"valid_trials":len(candidates),
            "selected_trial":trial,"phase_radians":p.tolist(),"selected":stats,
            "zero_phase":zero,"double_sample_resolution":finer,
            "noiseless":noiseless_decisions(k,spectra),
            "one_block_energy_ratio_to_scan_lower_bound":e/baseline_min,
            "energy_matching_full_repeats":repeats,
            "energy_matching_chips":c*repeats,
            "optimistic_continuous_energy_matching_chips":continuous_chips,
            "scan_chips":k,
            "parseval_continuous_chip_lower_bound":2*k*baseline_min,
            "decision":"reject this clipped-sum construction" if continuous_chips >= k else "energy test leaves a possible latency gain; BER test required",
        })
    report = {
        "experiment":"I26 actual two-state switch Fourier and necessary-energy audit",
        "parameters":{"N":N,"seed":SEED,"payload_bins":PAYLOAD_BINS.tolist(),"receiver_band":RX_BAND,"chip_duration":1,"reflection_states":[-1,1]},
        "baseline":{"optimized_single_tone_positive_bin_power_min":baseline_min,"max":baseline_max,
                    "continuous_limit_4_over_pi_squared":4/np.pi**2,
                    "ordinary_codebook":"eight fixed valid tuples, one chip; target-map information preinstalled; incompatible with dynamic target absent update"},
        "results":results,
        "limits":["Fourier grid, static flat unit channel, no AWGN or channel offsets.",
                  "Integer chip duration and full-symbol energy only; no claimed BER equivalence.",
                  "Optimized phase means the best of 65 stated trials, not a global optimum.",
                  "Actual zero-order-held switch Fourier coefficients include sinc and phase factors. Total physical energy is 1 per chip; receiver only keeps bins 1..256.",
                  "Real +/-1 phase reflection is favorable relative to a lossy 0/1 switch.",
                  "Finite-grid rejection does not prove impossibility of all regional codes or of high-SNR latency tradeoffs."]}
    out = Path(__file__).with_suffix('.json')
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({"baseline":report["baseline"],"results":[{k:v for k,v in r.items() if k in ('K','selected_trial','valid_trials','selected','noiseless','one_block_energy_ratio_to_scan_lower_bound','energy_matching_chips','optimistic_continuous_energy_matching_chips','scan_chips','decision')} for r in results]},ensure_ascii=False,indent=2))


if __name__ == '__main__':
    main()
