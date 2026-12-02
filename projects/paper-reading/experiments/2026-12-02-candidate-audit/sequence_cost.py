"""Original GF(2) completion sequences; no radio or MCU measurements.

Every state starts as an RREF basis. All repair packets are received.
One row XOR means a coefficient-row XOR plus its associated payload XOR.
REF defers backward elimination until completion; RREF maintains it at insertion.
Packet-selection search is an offline, full-state oracle and is reported separately.
"""
from collections import Counter
from pathlib import Path
import json
import random

WIDTH = 7
INITIAL = [[70,35,18,8], [42,16,1], [20,10,1], [34,8,6,1],
           [64,32,8,4,1], [33,16], [64,36,2,1]]


def reduce_row(v, basis):
    count = 0
    for row in basis:
        if v & (1 << (row.bit_length()-1)):
            v ^= row
            count += 1
    return v, count


def canonicalize(basis):
    out = []
    work = 0
    for row in basis:
        row, n = reduce_row(row, out)
        work += n
        if row:
            pivot = 1 << (row.bit_length()-1)
            updated = []
            for old in out:
                if old & pivot:
                    old ^= row
                    work += 1
                updated.append(old)
            out = sorted(updated+[row], reverse=True)
    return out, work


def insert(v, basis, mode):
    if len(basis) == WIDTH:
        return list(basis), 0, 0, False
    residual, forward = reduce_row(v, basis)
    if not residual:
        return list(basis), forward, 0, False
    updated = list(basis)
    maintenance = 0
    if mode == 'rref':
        pivot = 1 << (residual.bit_length()-1)
        for i, old in enumerate(updated):
            if old & pivot:
                updated[i] ^= residual
                maintenance += 1
    updated = sorted(updated+[residual], reverse=True)
    if mode == 'ref' and len(updated) == WIDTH:
        updated, maintenance = canonicalize(updated)
    return updated, forward, maintenance, True


def trial(initial, rule, mode='rref', forced_first=None):
    states = [list(b) for b in initial]
    receiver_ops = [0]*len(states)
    source_ops = 0
    trace = []
    search_row_xors = 0
    search_candidates = 0
    for step in range(WIDTH*len(states)):
        if all(len(b)==WIDTH for b in states):
            break
        menu = [1<<j for j in range(WIDTH)] if rule=='uncoded' else range(1,1<<WIDTH)
        candidates = []
        for v in menu:
            outputs = [insert(v,b,mode) for b in states]
            forward = [x[1] for x in outputs]
            work = [x[1]+x[2] for x in outputs]
            useful = sum(x[3] for x in outputs)
            search_row_xors += sum(work)
            search_candidates += 1
            if not useful:
                continue
            if rule=='sparse':
                key=(-useful,v.bit_count(),max(work),sum(work),v)
            elif rule=='forward_balanced':
                key=(-useful,max(forward),sum(forward),v.bit_count(),v)
            elif rule=='total_balanced':
                key=(-useful,max(work),sum(work),v.bit_count(),v)
            else:
                key=(-useful,max(work),sum(work),v)
            candidates.append((key,v,outputs))
        if step==0 and forced_first is not None:
            _,v,outputs=next(x for x in candidates if x[1]==forced_first)
        else:
            _,v,outputs=min(candidates,key=lambda x:x[0])
        costs=[x[1]+x[2] for x in outputs]
        source_ops += v.bit_count()-1
        receiver_ops=[a+b for a,b in zip(receiver_ops,costs)]
        states=[x[0] for x in outputs]
        trace.append({'vector':v,'forward':[x[1] for x in outputs],
                      'maintenance_or_final_backsolve':[x[2] for x in outputs],
                      'total_receiver_work':costs,'useful_receivers':sum(x[3] for x in outputs)})
    assert all(b == [1<<j for j in reversed(range(WIDTH))] for b in states)
    return {'packets':len(trace),'receiver_row_xors':receiver_ops,
            'receiver_total':sum(receiver_ops),'source_payload_xors':source_ops,
            'source_plus_receiver_payload_xors':source_ops+sum(receiver_ops),
            'largest_receiver_insertion':max(max(x['total_receiver_work']) for x in trace),
            'sum_of_per_packet_receiver_peaks':sum(max(x['total_receiver_work']) for x in trace),
            'offline_search_candidates':search_candidates,
            'offline_search_hypothetical_row_xors':search_row_xors,'trace':trace}


def random_basis(rng, rank):
    basis=[]
    while len(basis)<rank:
        row=rng.randrange(1,1<<WIDTH)
        basis,_=canonicalize(basis+[row])
    return basis


def main():
    assert all(canonicalize(b)[0]==b for b in INITIAL)
    witness={mode:{rule:trial(INITIAL,rule,mode) for rule in
                 ['sparse','forward_balanced','total_balanced','uncoded']}
             for mode in ['ref','rref']}
    forced={str(v):trial(INITIAL,'sparse','rref',v) for v in [80,22]}
    rng=random.Random(20261202)
    records=[]
    summary={mode:{rule:Counter() for rule in ['forward_balanced','total_balanced','uncoded']}
             for mode in ['ref','rref']}
    for case in range(64):
        initial=[random_basis(rng,rng.randrange(2,6)) for _ in range(7)]
        runs={mode:{rule:trial(initial,rule,mode) for rule in
                    ['sparse','forward_balanced','total_balanced','uncoded']}
              for mode in ['ref','rref']}
        compact={}
        for mode,strategies in runs.items():
            compact[mode]={k:{key:value for key,value in v.items() if key!='trace'}
                           for k,v in strategies.items()}
            baseline=strategies['sparse']
            for rule in summary[mode]:
                other=strategies[rule]
                for metric in ['packets','receiver_total','source_plus_receiver_payload_xors',
                               'largest_receiver_insertion','sum_of_per_packet_receiver_peaks']:
                    result=('lower' if other[metric]<baseline[metric] else
                            'higher' if other[metric]>baseline[metric] else 'equal')
                    summary[mode][rule][metric+'_'+result]+=1
        records.append({'case':case,'initial_bases':initial,'results':compact})
    result={'scope':'original synthetic loss-free repair suffix from prescribed RREF states',
            'width':WIDTH,'receivers':7,'seed':20261202,'random_cases':64,
            'rules':'maximize number of unfinished receivers gaining rank first; then stated cost objective',
            'shared_information':'instant exact state for all strategies; no feedback cost model',
            'cost_unit':'coefficient-row XOR with one associated same-length payload XOR; comparisons/copies omitted',
            'limits':['no MCU timing or packet-loss dynamics','prefix that formed initial states excluded equally',
                      'checksum/storage/feedback/control costs not modeled','no causal claim about real RX loss',
                      'full-state selection searches are offline and charged separately as operation counts',
                      'no implementation of all TSNC/IDNC/MDS families; uncoded systematic repair is included'],
            'witness':witness,'forced_first_then_same_sparse_rule':forced,
            'random_case_comparisons_to_sparse':summary,'random_case_records':records}
    path=Path(__file__).with_suffix('.json')
    path.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'witness':{m:{r:{k:v for k,v in out.items() if k!='trace'}
                                  for r,out in runs.items()} for m,runs in witness.items()},
                      'forced':{r:{k:v for k,v in out.items() if k!='trace'} for r,out in forced.items()},
                      'summary':summary},indent=2))


if __name__=='__main__':
    main()
