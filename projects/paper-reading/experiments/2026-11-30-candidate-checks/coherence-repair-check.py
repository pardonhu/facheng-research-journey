from pathlib import Path
import numpy as np,json
out=Path(__file__).resolve().parent
f0=100.; f1=600.
old=np.array([0.,.002,.004,.006]);
def residual(groups,f):
 total=0.
 for ts,phase in groups:
  y=np.exp(1j*(2*np.pi*f0*ts+phase)); d=np.exp(1j*2*np.pi*f*ts)
  a=np.vdot(d,y)/len(ts)
  total+=float(np.sum(np.abs(y-a*d)**2))
 return total
cases={'old_only':[(old,0.)],'one_new_phase_sample':[(old,0.),(np.array([.017]),.7)],'new_coherent_pair_1ms':[(old,0.),(np.array([.017,.018]),.7)],'new_coherent_pair_2ms':[(old,0.),(np.array([.017,.019]),.7)],'all_samples_independent':[(np.array([t]),.37*i) for i,t in enumerate([0,.002,.004,.006,.017,.018])]}
r={name:{'true_frequency_residual':residual(g,f0),'aliased_frequency_residual':residual(g,f1)} for name,g in cases.items()}
assert r['one_new_phase_sample']['aliased_frequency_residual']<1e-20
assert abs(r['new_coherent_pair_1ms']['aliased_frequency_residual']-2)<1e-10
assert r['all_samples_independent']['aliased_frequency_residual']<1e-20
(out/'coherence-repair-check.json').write_text(json.dumps(r,indent=2),encoding='utf-8');print(json.dumps(r,indent=2))
