"""Original candidate check: isolate forward phase from changing harmonic return.

Not a circuit simulation.  Single target, cubic memoryless diode approximation,
single-reflection forward/return paths, known ideal capacitive load dispersion.
All measured values are synthetic complex phasors.  Unknown static clutter is
included.  Hardware harmonic detectability and model residuals remain untested.
"""
import json
from pathlib import Path
import numpy as np
from numpy.polynomial import polynomial as poly

RNG = np.random.default_rng(20261207)
X = np.array([.05,.1,.2,.4,.8,1.6,3.2])
U = (1-1j*X)/(1+1j*X)  # Gamma at f for a capacitive load.
V = (1-3j*X)/(1+3j*X)  # Gamma at 3f for the SAME capacitor.
P = np.array([-2,4],complex)
Q = np.array([4,-2],complex)
assert np.max(abs(V-poly.polyval(U,P)/poly.polyval(U,Q))) < 1e-14
DESIGN = poly.polyvander(U,4)


def recover(z):
    # z=D+gamma*(E+a*u)^3*(H0+H1*Gamma3(u)).
    # y=Q*z is degree four. Q*y'-Q'*y cancels D and has a double
    # root at -E/a; the other roots are generically simple.
    y = np.linalg.lstsq(DESIGN,poly.polyval(U,Q)*z,rcond=None)[0]
    w = poly.polysub(poly.polymul(Q,poly.polyder(y)),poly.polymul(poly.polyder(Q),y))
    roots = poly.polyroots(w)
    pairs = [(abs(roots[i]-roots[j])/(1+abs(roots[i])+abs(roots[j])),i,j)
             for i in range(len(roots)) for j in range(i+1,len(roots))]
    gap,i,j = min(pairs)
    root = (roots[i]+roots[j])/2
    return -1/root, float(gap)


def trial(noise_db=None):
    e = np.exp(1j*RNG.uniform(-np.pi,np.pi))
    a = e*RNG.uniform(.05,.35)*np.exp(1j*RNG.uniform(-np.pi,np.pi))
    h0 = np.exp(1j*RNG.uniform(-np.pi,np.pi))
    h1 = RNG.uniform(.15,.7)*np.exp(1j*RNG.uniform(-np.pi,np.pi))
    gamma = np.exp(1j*RNG.uniform(-np.pi,np.pi))
    clutter = RNG.uniform(0,2)*np.exp(1j*RNG.uniform(-np.pi,np.pi))
    z = clutter+gamma*(e+a*U)**3*(h0+h1*V)
    off = clutter+gamma*e**3*h0
    clean = z.copy()
    if noise_db is not None:
        sigma = np.sqrt(np.mean(abs(z)**2)*10**(-noise_db/10)/2)
        z += sigma*(RNG.normal(size=len(z))+1j*RNG.normal(size=len(z)))
    ratio,gap = recover(z)
    true_power = abs(e+a*U)**2
    best = int(np.argmax(true_power))
    chosen = int(np.argmax(abs(1+ratio*U)**2))
    raw = int(np.argmax(abs(z)**2))
    diff = int(np.argmax(abs(z-off)**2))
    return {
        "relative_ratio_error":float(abs(ratio-a/e)/abs(a/e)),
        "correct_phase_state":chosen==best,
        "candidate_power_fraction":float(true_power[chosen]/true_power[best]),
        "raw_harmonic_power_fraction":float(true_power[raw]/true_power[best]),
        "off_subtracted_power_fraction":float(true_power[diff]/true_power[best]),
        "root_pair_gap":gap,
        "example":{"a_over_e":[float((a/e).real),float((a/e).imag)],
                   "h0":[float(h0.real),float(h0.imag)],"h1":[float(h1.real),float(h1.imag)],
                   "clutter":[float(clutter.real),float(clutter.imag)],
                   "true_power":true_power.tolist(),"raw_harmonic_power":(abs(clean)**2).tolist(),
                   "off_subtracted_power":(abs(clean-off)**2).tolist(),
                   "best_state":best,"candidate_state":chosen,"raw_state":raw,"off_subtracted_state":diff}}


def fixed_return_test():
    # Strong existing-tool baseline: subtract one absorbing-state reference.
    # With fixed return, this already gives the correct phase for order 2.
    total=1000
    correct=0
    raw_wrong=0
    for _ in range(total):
        a=.3*np.exp(1j*RNG.uniform(-np.pi,np.pi))
        gamma=np.exp(1j*RNG.uniform(-np.pi,np.pi))
        d=2*np.exp(1j*RNG.uniform(-np.pi,np.pi))
        z=d+gamma*(1+a*U)**2
        off=d+gamma
        optimum=int(np.argmax(abs(1+a*U)**2))
        correct+=int(np.argmax(abs(z-off)**2)==optimum)
        raw_wrong+=int(np.argmax(abs(z)**2)!=optimum)
    return {"trials":total,"off_subtracted_correct":correct,"raw_scan_wrong":raw_wrong}


def main():
    result={"assumptions":"single target; cubic harmonic model; static additive clutter; one helper; capacitive load; no mutual coupling or diode memory",
            "capacitor_normalized_values":X.tolist(),"design_condition_number":float(np.linalg.cond(DESIGN)),
            "fixed_return_second_harmonic_baseline":fixed_return_test(),"experiments":[]}
    for noise in (None,80,60,40):
        rows=[trial(noise) for _ in range(500)]
        result['experiments'].append({"complex_observation_snr_db":noise,"trials":len(rows),
            "correct_phase_states":sum(x['correct_phase_state'] for x in rows),
            "median_ratio_error":float(np.median([x['relative_ratio_error'] for x in rows])),
            "max_ratio_error":max(x['relative_ratio_error'] for x in rows),
            "candidate_mean_power_fraction":float(np.mean([x['candidate_power_fraction'] for x in rows])),
            "candidate_worst_power_fraction":min(x['candidate_power_fraction'] for x in rows),
            "raw_mean_power_fraction":float(np.mean([x['raw_harmonic_power_fraction'] for x in rows])),
            "off_subtracted_mean_power_fraction":float(np.mean([x['off_subtracted_power_fraction'] for x in rows])),
            "example":min(rows,key=lambda x:x['off_subtracted_power_fraction'])['example']})
    result['constrained_variable_projection']=variable_projection_audit()
    Path(__file__).with_suffix('.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k!='experiments'},indent=2))
    print(json.dumps([{k:v for k,v in e.items() if k!='example'} for e in result['experiments']],indent=2))
    print(json.dumps(result['constrained_variable_projection'],indent=2))


def fit_forward(z,u,v,order=3):
    # Given x=a/E, D and the two return-path coefficients are linear.
    # The absorbing reference is an eighth measured state, u=v=0.
    def residual(xy):
        x=xy[0]+1j*xy[1]
        f=(1+x*u)**order
        design=np.column_stack([np.ones(len(u)),f,v*f])
        c=np.linalg.lstsq(design,z,rcond=None)[0]
        r=design@c-z
        return np.r_[r.real,r.imag]
    grid=[r*np.exp(1j*t) for r in (.03,.1,.2,.4,.7)
          for t in np.linspace(-np.pi,np.pi,16,endpoint=False)]
    seeds=sorted(grid,key=lambda x:np.linalg.norm(residual([x.real,x.imag])))[:4]
    # Small damped Gauss-Newton solve avoids a heavyweight dependency.
    fits=[]
    for x in seeds:
        xy=np.array([x.real,x.imag]); damping=1e-4
        r=residual(xy)
        for _ in range(160):
            step=1e-5
            jac=np.column_stack([(residual(xy+step*np.eye(2)[j])-residual(xy-step*np.eye(2)[j]))/(2*step) for j in range(2)])
            move=np.linalg.solve(jac.T@jac+damping*np.eye(2),-jac.T@r)
            candidate=np.clip(xy+move,-.8,.8)
            new_r=residual(candidate)
            if np.dot(new_r,new_r)<np.dot(r,r):
                xy,r=candidate,new_r;damping=max(1e-12,damping/3)
                if np.linalg.norm(move)<1e-9:break
            else:
                damping=min(1e6,damping*10)
                if damping>=1e6:break
        fits.append((np.linalg.norm(r),xy))
    value,xy=min(fits,key=lambda r:r[0])
    return xy[0]+1j*xy[1],float(value)


def variable_projection_audit():
    # Independent trial/noise seeds from the original root-based experiment.
    cases=np.random.default_rng(2026120701)
    u=np.r_[U,0.];v=np.r_[V,0.]
    rows=[]
    for snr in (60,40,20):
        for index in range(50):
            x=cases.uniform(.05,.35)*np.exp(1j*cases.uniform(-np.pi,np.pi))
            a=np.exp(1j*cases.uniform(-np.pi,np.pi))
            b=cases.uniform(.15,.7)*np.exp(1j*cases.uniform(-np.pi,np.pi))
            d=cases.uniform(0,2)*np.exp(1j*cases.uniform(-np.pi,np.pi))
            truth=d+(1+x*u)**3*(a+b*v)
            noise=np.random.default_rng(2026120710+snr*100+index)
            sigma=np.sqrt(np.mean(abs(truth)**2)*10**(-snr/10)/2)
            observed=truth+sigma*(noise.normal(size=8)+1j*noise.normal(size=8))
            estimate,fit_error=fit_forward(observed,u,v)
            power=abs(1+x*u)**2
            best=float(np.max(power))
            method=int(np.argmax(abs(1+estimate*u)**2))
            raw=int(np.argmax(abs(observed)**2))
            diff=int(np.argmax(abs(observed-observed[7])**2))
            rows.append({'snr_db':snr,'case':index,
                         'candidate_regret':float(1-power[method]/best),
                         'raw_regret':float(1-power[raw]/best),
                         'difference_regret':float(1-power[diff]/best),
                         'candidate_harmful_stop':bool(power[method]<1),
                         'raw_harmful_stop':bool(power[raw]<1),
                         'difference_harmful_stop':bool(power[diff]<1),
                         'relative_ratio_error':float(abs(estimate-x)/abs(x)),
                         'fit_residual':fit_error})
    summaries=[]
    for snr in (60,40,20):
        group=[r for r in rows if r['snr_db']==snr]
        summary={'snr_db':snr,'trials':len(group),'samples_per_method':8}
        for name in ('candidate','raw','difference'):
            regret=[r[name+'_regret'] for r in group]
            summary[name]={'mean_power_regret':float(np.mean(regret)),
                           'p95_power_regret':float(np.quantile(regret,.95)),
                           'max_power_regret':max(regret),
                           'harmful_stops':sum(r[name+'_harmful_stop'] for r in group)}
        summaries.append(summary)
    return {'description':'8 equal noisy observations: 7 capacitor states and one absorbing state; harmful stop means chosen forward power below no-helper reference 1, not a statistical confidence claim',
            'summaries':summaries,'rows':rows}


if __name__=='__main__':main()
