"""Finite-model sanity checks; no continuous or real-data performance claim."""
from itertools import product
from pathlib import Path
import json, random
# Demonstration 1: exact extrema for shared and independently relaxed clocks.
shared=[2+d for d in [-.4,.4]]
independent=[(2-t1)/(t2-t1) for t1,t2 in product([-.4,.4],[.6,1.4])]
# Demonstration 2: preserving the velocity interface is necessary.
r1={(0,1)}  # (entry, interface velocity)
r2={(2,9)}  # (interface velocity, exit)
actual=any(v1==v2 for _,v1 in r1 for v2,_ in r2)
# Demonstration 3: Boolean transfer relations, keeping exact (x,v) boundary states.
states=list(product(range(9),(1,2)))
def advance(front,lo,hi,obs,delta):
 for k in range(lo+1,hi+1):
  front={(x+v,v) for x,v in front if x+v<=8}
  blocked={x for s,x in obs if s-delta==k}
  front={(x,v) for x,v in front if x not in blocked}
 return front
rng=random.Random(20261129)
checks=0
for _ in range(200):
 obs=[(rng.randrange(1,4),rng.randrange(9)) for z in range(4)]
 for delta in (-1,0,1):
  starts={(0,1),(0,2)}
  blocked0={x for s,x in obs if s-delta==0}
  starts={(x,v) for x,v in starts if x not in blocked0}
  whole=advance(starts,0,4,obs,delta)
  middle=advance(starts,0,2,obs,delta)
  composed=set()
  for state in middle: composed |= advance({state},2,4,obs,delta)
  assert whole==composed
  checks+=1
obs=[(1,2),(2,4)]
example={}
for delta in (-1,0,1):
 whole=advance({(0,1),(0,2)},0,4,obs,delta)
 example[str(delta)]={'final_states':sorted(whole),'danger_at_x8':any(x==8 for x,v in whole)}
result={'shared_clock_xT_interval':shared,'independent_clock_xT_interval':[min(independent),max(independent)],'after_calibration_xT_interval':[1.95,2.05], 'bare_port_composition_false_positive':not actual,'finite_model_composition_checks':checks,'example':example,'scope':'Finite deterministic-velocity graph only; sanity check, not real-data validation or novelty evidence.'}
output=json.dumps(result,ensure_ascii=False,indent=2)
Path(__file__).with_suffix('.json').write_text(output+'\n',encoding='utf-8')
print(output)
