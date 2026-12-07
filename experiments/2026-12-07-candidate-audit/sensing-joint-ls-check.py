"""Same fixed observations: ordinary joint nonlinear LS vs variable projection.
This is an implementation audit of an existing estimation tool, not a new algorithm.
"""
import importlib.util,json
from pathlib import Path
import numpy as np
p=Path(__file__).parent
spec=importlib.util.spec_from_file_location('cold',p/'sensing-coldstart-harmonic.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
u=np.r_[m.U,0.];v=np.r_[m.V,0.]
rng=np.random.default_rng(2026120791)
def joint(z):
 def unpack(t):return t[:4]+1j*t[4:]
 def residual(t):
  x,d,a,b=unpack(t);y=d+(1+x*u)**3*(a+b*v)-z
  return np.r_[y.real,y.imag]
 starts=[]
 for amp in (.03,.1,.2,.4,.7):
  for phase in np.linspace(-np.pi,np.pi,16,endpoint=False):
   x=amp*np.exp(1j*phase);f=(1+x*u)**3
   c=np.linalg.lstsq(np.column_stack([np.ones(8),f,v*f]),z,rcond=None)[0]
   a=np.r_[x,c];t=np.r_[a.real,a.imag];starts.append((np.linalg.norm(residual(t)),t))
 fits=[]
 for _,t in sorted(starts,key=lambda a:a[0])[:4]:
  damping=1e-4;r=residual(t)
  for _ in range(240):
   h=1e-5;j=np.column_stack([(residual(t+h*np.eye(8)[k])-residual(t-h*np.eye(8)[k]))/(2*h) for k in range(8)])
   step=np.linalg.solve(j.T@j+damping*np.eye(8),-j.T@r)
   s=t+step;s[[0,4]]=np.clip(s[[0,4]],-.8,.8);r2=residual(s)
   if r2@r2<r@r:
    t,r=s,r2;damping=max(1e-12,damping/3)
    if np.linalg.norm(step)<1e-9:break
   else:
    damping=min(1e6,damping*10)
    if damping>=1e6:break
  fits.append((float(np.linalg.norm(r)),complex(unpack(t)[0])))
 return min(fits,key=lambda a:a[0])
rows=[]
for k in range(10):
 x=rng.uniform(.05,.35)*np.exp(1j*rng.uniform(-np.pi,np.pi))
 a=np.exp(1j*rng.uniform(-np.pi,np.pi));b=.4*np.exp(1j*rng.uniform(-np.pi,np.pi));d=np.exp(1j*rng.uniform(-np.pi,np.pi))
 z=d+(1+x*u)**3*(a+b*v)
 if k>=5:
  sigma=np.sqrt(np.mean(abs(z)**2)*1e-4/2);z=z+sigma*(rng.normal(size=8)+1j*rng.normal(size=8))
 est,res=m.fit_forward(z,u,v);jres,jest=joint(z)
 rows.append({'case':k,'snr_db':None if k<5 else 40,'observations':[[float(t.real),float(t.imag)] for t in z], 'profile_residual':res,'joint_residual':jres,'ratio_difference':float(abs(est-jest)),'profile_state':int(np.argmax(abs(1+est*u)**2)),'joint_state':int(np.argmax(abs(1+jest*u)**2))})
out={'scope':'ordinary joint nonlinear LS fits x,D,A,B to the same known Gamma3 mapping and 8 complex observations; the reduced two-real-variable estimator is exactly its variable-projection form, not an algorithmic novelty','cases':rows,'max_residual_difference':max(abs(r['profile_residual']-r['joint_residual']) for r in rows),'same_selected_states':sum(r['profile_state']==r['joint_state'] for r in rows)}
Path(__file__).with_suffix('.json').write_text(json.dumps(out,indent=2),encoding='utf8')
print({k:v for k,v in out.items() if k!='cases'})
