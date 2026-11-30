from math import ceil, log2
import json
from pathlib import Path
out = Path(__file__).resolve().parent
rows=[]
for ports,time_bins,speed_bins,regions in [(2,8,2,9),(2,16,3,9),(2,32,5,9),(2,32,5,81),(2,32,5,729)]:
    states=ports*time_bins*speed_bins
    row=dict(ports=ports,time_bins=time_bins,speed_bins=speed_bins,regions=regions,states=states,dense_relation_bytes=ceil(regions*states*states/8))
    rows.append(row)
assert [r['dense_relation_bytes'] for r in rows] == [1152,10368,115200,1036800,9331200]
qrs=dict(true_events=10,estimated_events=10,matched_events=7,count_ratio_percent=100,precision_percent=70,recall_percent=70)
result=dict(description='Exact arithmetic for hypothetical finite-state encodings; not measured network traffic or a lower bound.',dense_bitpacked_relations=rows,qrs_counterexample=qrs)
(out/'representation-cost.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(result,ensure_ascii=False,indent=2))
