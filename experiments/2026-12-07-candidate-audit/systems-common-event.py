"""Synthetic audit of pre-detection LoRa event summaries, not a LoRa implementation.

Known symbol boundaries; independent integer CFO; AWGN; flat unit-gain channels.
All stations upload K complex moments per symbol, 8 bits per real component.
No claim of novelty, asynchronous operation, or measured receiver improvement.
"""
import json
from pathlib import Path
import numpy as np

SEED = 2026120703
N, M, G, K = 128, 24, 3, 8
TRIALS = 3000
rng = np.random.default_rng(SEED)
Q = np.array([1, 3, 7, 12, 19, 27, 43, 55])
PHASE = np.exp(2j * np.pi * np.outer(Q, np.arange(N)) / N)

def quantize(x, limit=4.0):
    def q(y):
        return np.clip(np.rint(y * 127 / limit), -127, 127) * limit / 127
    return q(x.real) + 1j * q(x.imag)

def features(energy_db, common, count):
    noise = (rng.normal(size=(count,G,M,N))+1j*rng.normal(size=(count,G,M,N)))/np.sqrt(2)
    if energy_db is not None:
        # E is post-dechirping signal energy; sample SNR = E/N.
        energy = 10**(energy_db/10)
        a = rng.integers(N, size=(count,1 if common else G,M))
        delta = rng.integers(N, size=(count,G,1))
        idx = (a + delta) % N
        np.put_along_axis(noise, idx[...,None],
            np.take_along_axis(noise, idx[...,None], -1) + np.sqrt(energy), -1)
    power = np.abs(noise)**2
    # DC omitted. Noise-only non-DC moments have unit complex variance.
    f = np.fft.fft(power, axis=-1)[...,Q]/np.sqrt(N)
    fq = quantize(f)
    dq = quantize(np.conj(f[:,:,:-1,:])*f[:,:,1:,:])
    raw = np.zeros(count)
    differential = np.zeros(count)
    for a,b in [(0,1),(0,2),(1,2)]:
        corr = np.mean(np.conj(fq[:,a])*fq[:,b],axis=1)
        raw += np.max((corr @ PHASE).real,axis=-1)
        differential += np.mean((np.conj(dq[:,a])*dq[:,b]).real,axis=(1,2))
    local_peak = power.max(-1).mean(-1).max(-1)
    local_energy = power.mean(axis=(-1,-2)).max(-1)
    # Same 128 bits/symbol: 8 pairs of 7-bit bin and 9-bit power, clipping at 32.
    topidx=np.argpartition(power,-K,axis=-1)[...,-K:]
    topval=np.take_along_axis(power,topidx,-1)
    topval=np.clip(np.rint(topval*511/32),0,511)*32/511
    sparse=np.zeros_like(power)
    np.put_along_axis(sparse,topidx,topval,-1)
    top_score=np.zeros(count)
    for a,b in [(0,1),(0,2),(1,2)]:
        fa=np.fft.fft(sparse[:,a],axis=-1)
        fb=np.fft.fft(sparse[:,b],axis=-1)
        c=np.fft.ifft(np.mean(np.conj(fa)*fb,axis=1),axis=-1).real
        top_score+=c.max(-1)
    # Full spectra with unknown CFO: higher-byte reference, NOT an optimal upper bound.
    cross = np.zeros(count)
    for a,b in [(0,1),(0,2),(1,2)]:
        fa=np.fft.fft(power[:,a]-1,axis=-1)
        fb=np.fft.fft(power[:,b]-1,axis=-1)
        c=np.fft.ifft(np.mean(np.conj(fa)*fb,axis=1),axis=-1).real
        cross += c.max(-1)
    return dict(raw_moments=raw,local_differential=differential,
                local_peak=local_peak,local_energy=local_energy,top_k=top_score,full_spectrum=cross)

def collect(energy_db, common):
    parts=[features(energy_db,common,min(100,TRIALS-i)) for i in range(0,TRIALS,100)]
    return {k:np.concatenate([p[k] for p in parts]) for k in parts[0]}

def tpr_at_one_percent(pos,neg):
    return {k:float(np.mean(pos[k]>np.quantile(neg[k],.99))) for k in pos}

def main():
    out={'seed':SEED,'N':N,'symbols':M,'gateways':G,'K':K,'trials_per_class':TRIALS,
         'raw_bits_per_gateway':M*K*16,'differential_bits_per_gateway':(M-1)*K*16,
         'common_transmission_budget_bits':M*K*16,
         'differential_padding_bits':K*16,
         'top_k_bits_per_gateway':M*K*(7+9),
         'quantization':'signed 8 bit each real/imag, clip at +/-4, no fitted range',
         'assumptions':['known aligned symbol boundaries','integer constant CFO',
            'independent AWGN','flat unit-amplitude channel','no preamble, CRC, coding or multipath'],
         'results':[]}
    null=collect(None,True)
    for db in [3,6,9,12]:
        same=collect(db,True)
        different=collect(db,False)
        out['results'].append({'post_dechirp_energy_db':db,
          'per_sample_snr_db':float(db-10*np.log10(N)),
          'tpr_vs_noise_at_1pct_fpr':tpr_at_one_percent(same,null),
          'tpr_common_vs_independent_packets_at_1pct_fpr':tpr_at_one_percent(same,different)})
    # Unquantized differential is exactly recoverable from original moments.
    identity_rng=np.random.default_rng(SEED+1)
    p=identity_rng.exponential(size=(M,N))
    direct=np.stack([np.sum(p[:-1]*np.roll(p[1:],-r,axis=-1),axis=-1)
                     for r in range(N)],axis=-1)
    pf=np.fft.fft(p,axis=-1)
    cloud=np.conj(pf[:-1])*pf[1:]
    out['correlation_fourier_identity_max_error']=float(
        np.max(np.abs(np.fft.fft(direct,axis=-1)-cloud)))
    p=Path(__file__).with_suffix('.json');p.write_text(json.dumps(out,indent=2),encoding='utf8')
    print(json.dumps(out,indent=2))

if __name__=='__main__': main()
