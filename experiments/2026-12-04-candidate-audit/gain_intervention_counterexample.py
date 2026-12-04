import json
import numpy as np
N=512
t=np.arange(N)
x=np.sin(2*np.pi*5*t/N)+0.2*np.sin(2*np.pi*15*t/N)
a=0.15
x_alt=x+a*x**3
g=np.random.default_rng(20261204).choice([0.5,1.0],N)
y=g*x+a*(g*x)**3
y_alt=g*x_alt
F=np.column_stack([np.ones(N)]+[f(2*np.pi*k*t/N) for k in range(1,49) for f in (np.cos,np.sin)])
yhat=[]
for gain in (1.0,0.5):
    mask=g==gain
    coef=np.linalg.lstsq(F[mask],y[mask],rcond=None)[0]
    yhat.append(F@coef)
xhat=(8*yhat[1]-yhat[0])/3
print(json.dumps({'fixed_gain_world_difference':float(np.max(abs(x+a*x**3-x_alt))),'controlled_relative_difference':float(np.linalg.norm(y-y_alt)/np.linalg.norm(y)),'interpolated_baseline_relative_error':float(np.linalg.norm(xhat-x)/np.linalg.norm(x)),'interpolated_baseline_max_error':float(np.max(abs(xhat-x)))},indent=2))
