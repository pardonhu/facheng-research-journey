"""Synthetic gain intervention audit with a fixed analog bandwidth.

No experimental data, neural training, or hardware claims. NumPy only.
The periodic ideal low-pass operator is an explicit mathematical model,
not an implementable zero-delay analog filter. Positive smooth gain and
memoryless cubic distortion precede that filter. All ADC records use the
same duration, sample rate, and analog bandwidth.
"""
import json
from pathlib import Path
import numpy as np

FS_ADC = 128
B = 48
ALPHA = 0.15


def basis(t, bandwidth=B):
    cols = [np.ones_like(t)]
    for k in range(1, bandwidth + 1):
        cols += [np.sqrt(2) * np.cos(2*np.pi*k*t),
                 np.sqrt(2) * np.sin(2*np.pi*k*t)]
    return np.column_stack(cols)


def lowpass(v, cutoff=B):
    spectrum = np.fft.rfft(v)
    spectrum[cutoff+1:] = 0
    return np.fft.irfft(spectrum, n=len(v))


def normalized_norm(v, reference):
    return float(np.linalg.norm(v) / np.linalg.norm(reference))


def fast_gain_counterexamples(n):
    t = np.arange(n) / n
    x = np.sin(2*np.pi*5*t) + .2*np.sin(2*np.pi*15*t)
    rows = []
    for control_bw in [None, 32.0]:
        for fm in [8, 16, 32, 64, 96, 128, 256]:
            response = 1.0 if control_bw is None else 1/(1+1j*fm/control_bw)
            amplitude = .25*abs(response)
            gain = .75 + amplitude*np.cos(2*np.pi*fm*t+np.angle(response))
            # g^3 DC / g DC for a sinusoidal gain.
            effective_cubic = ALPHA*(.75**2 + 1.5*amplitude**2)
            x_linear = x + effective_cubic*x**3
            raw_a = gain*x + ALPHA*(gain*x)**3
            raw_b = gain*x_linear
            adc_a = lowpass(raw_a)[::n//FS_ADC]
            adc_b = lowpass(raw_b)[::n//FS_ADC]
            rows.append({
                'gain_frequency_hz': fm,
                'gain_control_3db_hz': control_bw,
                'gain_amplitude': float(amplitude),
                'relative_difference_before_filter': normalized_norm(raw_a-raw_b,raw_a),
                'relative_difference_at_adc': normalized_norm(adc_a-adc_b,adc_a),
                'distinct_input_relative_difference': normalized_norm(x_linear-x,x),
            })
    return rows


def equivalent_inputs(n=2048):
    t = np.arange(n) / n
    F = basis(t)
    Fadc = basis(np.arange(FS_ADC)/FS_ADC)
    x = np.sin(2*np.pi*5*t) + .2*np.sin(2*np.pi*15*t)
    schedules = {
        'fixed_low_gain': np.full(n,.5),
        'smooth_gain_16hz': .75+.25*np.cos(2*np.pi*16*t),
        'control_limited_gain_16hz': .75+np.real(.25/(1+1j*.5)*np.exp(2j*np.pi*16*t)),
    }
    results = []
    for name,gain in schedules.items():
        ycoeff = F.T@(gain*x + ALPHA*(gain*x)**3)/n
        yadc = Fadc@ycoeff
        # The estimator receives only the ADC record. Recovering these
        # coefficients is exact because its bandwidth is below Nyquist.
        ycoeff = Fadc.T@yadc/FS_ADC
        linear_j = F.T@(gain[:,None]*F)/n
        initial = np.linalg.solve(linear_j,ycoeff)
        for assumed_alpha in [0.0,.05,.15,.30]:
            coefficients = initial.copy()
            for iteration in range(25):
                xhat = F@coefficients
                residual = F.T@(gain*xhat + assumed_alpha*(gain*xhat)**3)/n-ycoeff
                if np.linalg.norm(residual) < 1e-12:
                    break
                weights = gain+3*assumed_alpha*gain**3*xhat**2
                jacobian = F.T@(weights[:,None]*F)/n
                coefficients -= np.linalg.solve(jacobian,residual)
            xhat = F@coefficients
            predicted = Fadc@(F.T@(gain*xhat+assumed_alpha*(gain*xhat)**3)/n)
            results.append({
                'schedule': name, 'assumed_cubic': assumed_alpha,
                'iterations': iteration,
                'adc_relative_fit_error': normalized_norm(predicted-yadc,yadc),
                'input_relative_error': normalized_norm(xhat-x,x),
                'output_real_degrees_of_freedom': F.shape[1],
                'unknowns_with_cubic_parameter': F.shape[1]+1,
                'linear_input_jacobian_condition': float(np.linalg.cond(linear_j)),
            })
    # The true alpha remains recoverable if the input is separately known.
    # This deliberately gives the oracle information absent from the blind task.
    g = schedules['smooth_gain_16hz']
    y = F.T@(g*x+ALPHA*(g*x)**3)/n
    linear = F.T@(g*x)/n
    cubic = F.T@((g*x)**3)/n
    oracle_alpha = float(np.dot(cubic,y-linear)/np.dot(cubic,cubic))
    return results, oracle_alpha


def main():
    fast32 = fast_gain_counterexamples(FS_ADC*32)
    fast64 = fast_gain_counterexamples(FS_ADC*64)
    fits, oracle = equivalent_inputs()
    assert all(r['adc_relative_fit_error'] < 1e-10 for r in fits)
    assert all(r['input_relative_error'] > .01 for r in fits if r['assumed_cubic'] != ALPHA)
    assert all(r['input_relative_error'] < 1e-10 for r in fits if r['assumed_cubic'] == ALPHA)
    assert all(r['relative_difference_at_adc'] < 1e-10 for r in fast32 if r['gain_frequency_hz'] >= 96)
    convergence = max(abs(a['relative_difference_at_adc']-b['relative_difference_at_adc'])
                      for a,b in zip(fast32,fast64))
    assert convergence < 1e-10
    output = {
        'model': {'duration_s':1,'adc_rate_hz':FS_ADC,'analog_lowpass_hz':B,
                  'high_rate_hz':[FS_ADC*32,FS_ADC*64],
                  'input_tones_hz':[5,15],'input_declared_bandwidth_hz':B,
                  'true_cubic':ALPHA,'noise':'none; ambiguity already exists without noise',
                  'gain_response':'smooth sinusoid, with optional first-order 32Hz control response',
                  'assumption':'periodic steady state; ideal low-pass; memoryless cubic'},
        'fast_gain_32x':fast32,'grid_convergence_max_difference':convergence,
        'equivalent_inputs':fits,'known_input_oracle_alpha':oracle,
        'interpretation':'All three schedules admit exact fits at distinct nonlinear coefficients. '
                         'The full-band unknown input absorbs the gain-conditioned distortion. '
                         'Fast gain sidebands are also removed by the common analog low-pass.'
    }
    target=Path(__file__).with_suffix('.json')
    target.write_text(json.dumps(output,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(json.dumps({'result_file':target.name,'grid_convergence':convergence,
                     'fits':fits,'fast_gain_32x':fast32,'known_input_oracle_alpha':oracle},indent=2))


if __name__ == '__main__':
    main()
