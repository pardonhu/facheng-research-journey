"""A finite-dimensional, noiseless mechanism test, not a hardware result.

Known gain precedes a real memoryless cubic. All methods get the same
128 samples; input belongs to a 97-real-dimensional Fourier space.
"""
import json
from pathlib import Path
import numpy as np

N, K, TRUE_C = 128, 48, 0.15
n = np.arange(N)
x = np.sin(2*np.pi*5*n/N) + 0.2*np.sin(2*np.pi*15*n/N)
B = np.column_stack([np.ones(N)] + [v for k in range(1,K+1)
    for v in (np.cos(2*np.pi*k*n/N), np.sin(2*np.pi*k*n/N))])
rng = np.random.default_rng(20261204)
g = np.array([0.5]*64 + [1.0]*64)
rng.shuffle(g)
c_grid = np.linspace(0, 0.4, 4001)
mask = np.abs(np.fft.fftfreq(N)*N) > K

def invert_cubic(y, cs):
    cs = np.asarray(cs).reshape(-1,1)
    z = np.broadcast_to(y, (len(cs), N)).copy()
    for _ in range(30):
        z -= (z + cs*z**3 - y)/(1+3*cs*z**2)
    return z

def spectrum_search(gain):
    y = gain*x + TRUE_C*(gain*x)**3
    z = invert_cubic(y, c_grid)
    x_c = z/gain
    f = np.fft.fft(x_c, axis=1)
    energy = np.sum(np.abs(f[:,mask])**2, axis=1)/N**2
    best = int(np.argmin(energy))
    i_true = int(np.argmin(np.abs(c_grid-TRUE_C)))
    return y, {
        "best_grid_c":float(c_grid[best]),
        "outband_mean_square_at_c0":float(energy[0]),
        "outband_mean_square_at_true_c":float(energy[i_true]),
        "grid_candidates_below_1e-20":c_grid[energy<1e-20].tolist(),
        "relative_x_error_at_c0":float(np.linalg.norm(x_c[0]-x)/np.linalg.norm(x)),
        "relative_x_error_at_best":float(np.linalg.norm(x_c[best]-x)/np.linalg.norm(x)),
        "c0_bin15_amplitude":float(2*np.abs(f[0,15])/N),
        "true_c_bin15_amplitude":float(2*np.abs(f[i_true,15])/N),
        "max_inverse_residual":float(np.max(np.abs(z+c_grid[:,None]*z**3-y))),
    }

def joint_ls(y, gain, c_init):
    x_init = invert_cubic(y, [c_init])[0]/gain
    theta = np.linalg.lstsq(B,x_init,rcond=None)[0]
    initial = np.r_[theta, c_init]
    def residual(p):
        gx=gain*(B@p[:-1])
        return gx+p[-1]*gx**3-y
    def jacobian(p):
        xx=B@p[:-1]
        gx=gain*xx
        return np.column_stack([(gain*(1+3*p[-1]*gx**2))[:,None]*B,gx**3])
    p=initial.copy()
    for iteration in range(100):
        rr=residual(p)
        if np.linalg.norm(rr)<1e-12:
            break
        step=np.linalg.lstsq(jacobian(p),-rr,rcond=None)[0]
        alpha=1.0
        for _ in range(40):
            candidate=p+alpha*step
            candidate[-1]=np.clip(candidate[-1],0,0.4)
            if np.linalg.norm(residual(candidate)) < np.linalg.norm(rr):
                p=candidate
                break
            alpha*=0.5
        else:
            break
    xhat=B@p[:-1]
    return {"initial_c":c_init,"estimated_c":float(p[-1]),
        "relative_x_error":float(np.linalg.norm(xhat-x)/np.linalg.norm(x)),
        "max_observation_residual":float(np.max(np.abs(residual(p)))),
        "iterations":iteration,"jacobian_rank":int(np.linalg.matrix_rank(jacobian(p))),
        "jacobian_smallest_singular_value":float(np.linalg.svd(jacobian(p),compute_uv=False)[-1])}

def omp_interpolation(samples, positions):
    """Give the two-tone test its strongest obvious sparse alternative."""
    A=B[positions]
    norms=np.linalg.norm(A,axis=0)
    normalized=A/norms
    support=[]
    residual=samples.copy()
    for _ in range(32):
        scores=np.abs(normalized.T@residual)
        scores[support]=-1
        support.append(int(np.argmax(scores)))
        coefficients=np.linalg.lstsq(A[:,support],samples,rcond=None)[0]
        residual=samples-A[:,support]@coefficients
        if np.linalg.norm(residual)<1e-11:
            break
    return B[:,support]@coefficients,len(support),float(np.linalg.norm(residual))

fixed_y,fixed_search=spectrum_search(np.ones(N))
mod_y,mod_search=spectrum_search(g)
substream_y={}
for level in [0.5,1.0]:
    idx=g==level
    theta=np.linalg.lstsq(B[idx],mod_y[idx],rcond=None)[0]
    substream_y[level]=B@theta
interp_x=(8*substream_y[0.5]-substream_y[1.0])/3
sparse_low,k_low,r_low=omp_interpolation(mod_y[g==0.5],g==0.5)
sparse_high,k_high,r_high=omp_interpolation(mod_y[g==1.0],g==1.0)
sparse_x=(8*sparse_low-sparse_high)/3
result={"setup":{"N":N,"input_max_fourier_bin":K,"input_real_dof":B.shape[1],
    "true_c":TRUE_C,"gain_seed":20261204,"samples_each_gain":64,
    "sample_noise":"none","model":"discrete instantaneous gain + memoryless real cubic; no analog front-end or switching dynamics"},
    "fixed_gain_spectral_objective":fixed_search,"modulated_gain_spectral_objective":mod_search,
    "fixed_gain_joint_ls":[joint_ls(fixed_y,np.ones(N),c) for c in [0,0.15,0.4]],
    "modulated_gain_joint_ls":[joint_ls(mod_y,g,c) for c in [0,0.05,0.25,0.4]],
    "independent_interpolation":{"submatrix_rank":[int(np.linalg.matrix_rank(B[g==v])) for v in [0.5,1.0]],
       "relative_x_error_min_norm_interpolation":float(np.linalg.norm(interp_x-x)/np.linalg.norm(x))},
    "sparse_substream_omp_then_elimination":{"selected_terms_each_gain":[k_low,k_high],
       "substream_fit_norms":[r_low,r_high],
       "relative_x_error":float(np.linalg.norm(sparse_x-x)/np.linalg.norm(x))}}
Path(__file__).with_suffix('.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps(result,ensure_ascii=False,indent=2))
