"""I15 falsification check, synthetic BPSK/AWGN, not a neural receiver benchmark.
NumPy only. Public orthonormal basis is fixed before fresh payload/noise draws.
The exact BCE certificate is from yesterday's elementary identity.
No physical measurements, training, adaptive basis upload, or invented airtime.
"""
import json, math, pathlib
import numpy as np

OUT=pathlib.Path(__file__).with_suffix('.json')
B=1024; TRIALS=256; THETA=0.5; STEP=0.2
MS=[1,2,4,8,16,32,64,91,128,256,512,1024]

def htransform(a):
    z=np.asarray(a,dtype=float).copy(); h=1
    while h < z.shape[-1]:
        v=z.reshape(*z.shape[:-1],-1,2*h)
        u=v[...,:h].copy(); w=v[...,h:2*h].copy()
        v[...,:h]=u+w; v[...,h:2*h]=u-w
        h*=2
    return z/math.sqrt(z.shape[-1])

def bce(l,y): return np.mean(np.logaddexp(0,l)-y*l,axis=-1)
def summary(a):
    a=np.asarray(a)
    return {'mean':float(a.mean()), 'p10':float(np.quantile(a,.1)), 'p90':float(np.quantile(a,.9))}

rng=np.random.default_rng(20261130)
sample_rng=np.random.default_rng(101)
matrix_rng=np.random.default_rng(102)
rows=[]
for snr in [0.,3.,6.]:
    sigma2=1/(2*10**(snr/10))
    y=rng.integers(0,2,(TRIALS,B)); x=2*y-1+rng.normal(0,math.sqrt(sigma2),(TRIALS,B))
    l=THETA*x; p=1/(1+np.exp(-l)); g=np.mean(x*(p-y),axis=1)
    xc=htransform(x); yc=htransform(y-.5)
    original=bce(l,y); fullnew=(THETA-STEP*g)[:,None]*x
    for m in MS:
        # Fixed first m Hadamard rows. Other fixed orthonormal subspaces have same
        # expected energy because E[xx^T]=(1+sigma2)*I.
        xm=xc.copy(); xm[:,m:]=0; px=htransform(xm)
        gh=np.mean(x*(p-.5),axis=1)-np.sum(xc[:,:m]*yc[:,:m],axis=1)/B
        new=(THETA-STEP*gh)[:,None]*x; dl=new-l
        delta=bce(new,y)-original
        dlc=htransform(dl); dlp=dlc.copy(); dlp[:,m:]=0
        residual=dl-htransform(dlp)
        estimate=np.mean(np.logaddexp(0,new)-np.logaddexp(0,l)-.5*dl,axis=1)-np.sum(yc[:,:m]*dlc[:,:m],axis=1)/B
        bound=np.mean(abs(residual),axis=1)/2
        assert np.all(abs(delta-estimate)<=bound+1e-12)
        accepted=estimate+bound<0
        assert np.all(delta[accepted]<1e-12)
        # Exact aggregate row takes ceil(log2(B+1))=11 bits. No header/index cost:
        # deliberately optimistic lower-cost accounting for this candidate.
        bits=m*math.ceil(math.log2(B+1)); n=min(bits,B)
        # Pseudorandom public sample order -> no index request. Each label one bit.
        sample_order=np.array([sample_rng.permutation(B)[:n] for _ in range(TRIALS)])
        sampled=np.take_along_axis(x*(p-y),sample_order,axis=1).mean(axis=1)
        snew=(THETA-STEP*sampled)[:,None]*x
        sdelta=bce(snew,y)-original
        # Check a simple strengthened sketch baseline: re-scale the observed
        # cross moment by B/m. This is a random-feature moment estimator, not
        # the certified orthogonal-projection gradient from yesterday.
        grescale=np.mean(x*(p-.5),axis=1)-np.sum(xc[:,:m]*yc[:,:m],axis=1)/m
        rn=(THETA-STEP*grescale)[:,None]*x; rd=rn-l; rdc=htransform(rd)
        rdp=rdc.copy(); rdp[:,m:]=0
        rbound=np.mean(abs(rd-htransform(rdp)),axis=1)/2
        rest=np.mean(np.logaddexp(0,rn)-np.logaddexp(0,l)-.5*rd,axis=1)-np.sum(yc[:,:m]*rdc[:,:m],axis=1)/B
        rdelta=bce(rn,y)-original
        assert np.all(abs(rdelta-rest)<=rbound+1e-12)
        rows.append({'snr_db':snr,'m':m,'aggregate_bits':bits,'sample_labels':n,
          'projected_energy_ratio':summary(np.sum(px**2,axis=1)/np.sum(x*x,axis=1)),
          'gradient_absolute_error':summary(abs(gh-g)),
          'same_batch_bce_delta':summary(delta),
          'true_descent_fraction':float(np.mean(delta<0)),
          'certified_fraction':float(np.mean(accepted)),
          'sample_true_descent_fraction':float(np.mean(sdelta<0)),
          'sample_bce_delta':summary(sdelta),
          'rescaled_sketch_true_descent_fraction':float(np.mean(rdelta<0)),
          'rescaled_sketch_gradient_error':summary(abs(grescale-g)),
          'rescaled_sketch_certified_fraction':float(np.mean(rest+rbound<0)),
          'sample_gradient_error':summary(abs(sampled-g)),
          'full_bce_delta':summary(bce(fullnew,y)-original)})

# A concrete syndrome/IR control at high SNR: a publicly fixed random binary
# 32x1024 matrix sends 32 syndrome bits; receiver enumerates 0,1,2 hard-decision
# errors. A separate fixed 32-bit random linear hash validates the candidate.
# This is bounded-distance side-information decoding, NOT an optimal SW code.
codes=matrix_rng.integers(0,2**32,B,dtype=np.uint64)
checks=matrix_rng.integers(0,2**32,B,dtype=np.uint64)
table={0:[]}
for i in range(B): table.setdefault(int(codes[i]),[]).append((i,))
for i in range(B):
    for j in range(i+1,B): table.setdefault(int(codes[i]^codes[j]),[]).append((i,j))
def parity_word(bits,cols):
    return int(np.bitwise_xor.reduce(cols[np.flatnonzero(bits)],initial=np.uint64(0)))
sw=[]
for snr in [6.,8.]:
    ok=bad=reject=0; errs=[]
    for _ in range(TRIALS):
        y=rng.integers(0,2,B,dtype=np.uint8)
        x=2*y.astype(float)-1+rng.normal(0,math.sqrt(1/(2*10**(snr/10))),B)
        hard=(x>0).astype(np.uint8); syndrome=parity_word(y^hard,codes)
        candidates=([()] if syndrome==0 else [])+table.get(syndrome,[])
        accepted=None
        for positions in candidates:
            z=hard.copy(); z[list(positions)]^=1
            if parity_word(z,checks)==parity_word(y,checks): accepted=z; break
        errs.append(int(np.count_nonzero(y^hard)))
        if accepted is None: reject+=1
        elif np.array_equal(accepted,y): ok+=1
        else: bad+=1
    sw.append({'snr_db':snr,'syndrome_bits':32,'hash_bits':32,'full_payload_bits':B,
       'exact_recovered_fraction':ok/TRIALS,'rejected_fraction':reject/TRIALS,
       'undetected_error_fraction_observed':bad/TRIALS,'raw_errors':summary(errs),
       'mean_feedback_bits_with_full_payload_fallback':64+reject/TRIALS*B})

sens=[]
srng=np.random.default_rng(20261131)
sy=srng.integers(0,2,(TRIALS,B)); sx=2*sy-1+srng.normal(0,math.sqrt(.5),(TRIALS,B))
sxc=htransform(sx); syc=htransform(sy-.5)
for theta0 in [.25,.5,1.,2.,4.,8.]:
    sl=theta0*sx; sp=1/(1+np.exp(-sl)); sg=np.mean(sx*(sp-sy),axis=1)
    sh=np.mean(sx*(sp-.5),axis=1)-np.sum(sxc[:,:8]*syc[:,:8],axis=1)/B
    sn=(theta0-STEP*sh)[:,None]*sx; sd=sn-sl; sdc=htransform(sd); sdp=sdc.copy();sdp[:,8:]=0
    se=np.mean(np.logaddexp(0,sn)-np.logaddexp(0,sl)-.5*sd,axis=1)-np.sum(syc[:,:8]*sdc[:,:8],axis=1)/B
    sb=np.mean(abs(sd-htransform(sdp)),axis=1)/2
    sens.append({'snr_db':0.,'theta0':theta0,'population_optimal_theta':4.,'m':8,
      'true_gradient_mean':float(sg.mean()),'projected_gradient_mean':float(sh.mean()),
      'projected_true_descent_fraction':float(np.mean(bce(sn,sy)<bce(sl,sy))),
      'certified_fraction':float(np.mean(se+sb<0))})

result={'model':{'B':B,'trials_per_snr':TRIALS,'channel':'x=(2y-1)+N(0,1/(2*EbN0))',
  'payload':'independent equiprobable uncoded bits','logit':'theta*x, single scalar theta',
  'initial_theta':THETA,'step':STEP,'seed':20261130,
  'public_sample_seed':101,'public_matrix_seed':102,
  'scope':'same-batch BCE, no future BER or neural adaptation claim; header/basis index costs omitted in favor of sketch'},
  'projection_identity':'E||P x||^2 / E||x||^2 = m/B for any fixed rank-m orthoprojector independent of this batch',
  'results':rows,'bounded_distance_syndrome_control':sw,'initialization_sensitivity':sens}
OUT.write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps({'syndrome':sw,'initialization_sensitivity':sens},indent=2))
