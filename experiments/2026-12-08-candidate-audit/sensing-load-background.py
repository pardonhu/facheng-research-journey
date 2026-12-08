"""Original finite-model falsification of I28, not a hardware result.

Reuse Dec 7's exact 40-dB cases, noise vectors, eight load states and fitter.
The only intervention is a smooth load-dependent additive harmonic. The main
model J=b*v represents source-generated third harmonic reflected by the helper.
The auxiliary J=b*u check is a generic smooth-load surrogate. Neither is a
calibrated description of real hardware.
"""
import importlib.util
import json
from pathlib import Path
import sys
import numpy as np

sys.dont_write_bytecode = True
SOURCE = Path(__file__).resolve().parents[1] / '2026-12-07-candidate-audit' / 'sensing-coldstart-harmonic.py'
spec = importlib.util.spec_from_file_location('dec7', SOURCE)
prior = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prior)


def main(profile='pa_harmonic'):
    u = np.r_[prior.U, 0.]
    v = np.r_[prior.V, 0.]
    cases = np.random.default_rng(2026120701)
    backgrounds = np.random.default_rng(2026120801)
    rows = []
    for snr in (60, 40):
        for index in range(50):
            x = cases.uniform(.05, .35) * np.exp(1j * cases.uniform(-np.pi, np.pi))
            a = np.exp(1j * cases.uniform(-np.pi, np.pi))
            b = cases.uniform(.15, .7) * np.exp(1j * cases.uniform(-np.pi, np.pi))
            d = cases.uniform(0, 2) * np.exp(1j * cases.uniform(-np.pi, np.pi))
            if snr != 40:
                continue
            target = (1 + x*u)**3 * (a + b*v)
            truth = d + target
            noise = np.random.default_rng(2026120710 + snr*100 + index)
            sigma = np.sqrt(np.mean(abs(truth)**2) * 10**(-snr/10) / 2)
            observed = truth + sigma * (noise.normal(size=8) + 1j*noise.normal(size=8))
            # Same realization and same absolute noise at every background level.
            direction = v if profile == 'pa_harmonic' else u
            j_unit = np.sqrt(np.mean(abs(target)**2)) * np.exp(1j*backgrounds.uniform(-np.pi, np.pi)) * direction
            power = abs(1 + x*u)**2
            best = float(np.max(power))
            control = None
            for level in (0., .03, .1, .3):
                z = observed + level*j_unit
                estimate, residual = prior.fit_forward(z, u, v)
                action = int(np.argmax(abs(1 + estimate*u)**2))
                if level == 0:
                    control = (estimate, action)
                rows.append({'case': index, 'background_amplitude': level,
                             'chosen_state': action, 'best_state': int(np.argmax(power)),
                             'regret': float(1-power[action]/best),
                             'harmful_stop': bool(power[action]<1),
                             'normalized_fit_residual': float(residual/np.linalg.norm(z)),
                             'raw_regret': float(1-power[np.argmax(abs(z)**2)]/best),
                             'difference_regret': float(1-power[np.argmax(abs(z-z[7])**2)]/best),
                             'forward_ratio': [float(x.real),float(x.imag)]})
            # An ideal background trace is extra information, not a free baseline.
            z_calibrated = (observed + .3*j_unit) - .3*j_unit
            recovered, action_error = prior.fit_forward(z_calibrated, u, v)
            assert int(np.argmax(abs(1+recovered*u)**2)) == control[1]
            assert np.max(abs(z_calibrated-observed)) < 1e-14
    summaries=[]
    for level in (0., .03, .1, .3):
        group=[r for r in rows if r['background_amplitude']==level]
        summaries.append({'background_amplitude':level,'trials':len(group),
          'mean_regret':float(np.mean([r['regret'] for r in group])),
          'max_regret':max(r['regret'] for r in group),
          'harmful_stops':sum(r['harmful_stop'] for r in group),
          'median_normalized_residual':float(np.median([r['normalized_fit_residual'] for r in group])),
          'low_residual_harmful_cases':[r['case'] for r in group if r['harmful_stop'] and r['normalized_fit_residual']<.01],
          'raw_mean_regret':float(np.mean([r['raw_regret'] for r in group])),
          'difference_mean_regret':float(np.mean([r['difference_regret'] for r in group]))})
    output={'scope':'Synthetic paired intervention; no circuit simulation, measured clutter, confidence guarantee, or startup result.',
      'unchanged':{'cases_seed':2026120701,'noise_seed_formula':'2026120710+40*100+index',
      'snr_db_control':40,'states':8,'trials':50,'normalized_capacitances':prior.X.tolist(),
      'fitter':'Unmodified Dec 7 variable projection, ordinary nonlinear least-squares objective'},
      'changed':f'Only additive J_i; profile={profile}; one new phase per case reused across beta; additive noise frozen.',
      'background_model': 'beta * target_RMS * exp(j*theta) * Gamma3_i' if profile=='pa_harmonic' else 'beta * target_RMS * exp(j*theta) * u_i',
      'ideal_calibration_check':'All 50 corrected observations match the control within 1e-14, with identical actions; calibration acquisition not cost-free.',
      'summaries':summaries,'rows':rows}
    result_path=Path(__file__).with_suffix('.json') if profile=='pa_harmonic' else Path(__file__).with_name('sensing-load-background-generic-u.json')
    result_path.write_text(json.dumps(output,indent=2),encoding='utf8')
    print(json.dumps({'profile':profile,'summaries':summaries},indent=2))


if __name__=='__main__':
    main('generic_u')
    main()
