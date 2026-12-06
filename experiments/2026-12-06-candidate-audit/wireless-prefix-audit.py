"""Exact information audit, NOT a wireless deployment simulation.

Three mandatory records A/B/C share a deadline. Successful A/B packets also
reveal one binary PHY diagnostic. Their delivery probability is q. There are
four equiprobable persistent hidden states (u,v). C has two one-slot modes;
mode u XOR v succeeds. All delivery, failed-attempt and prefix slots count.
This intentionally synthetic synergy example establishes an information gap
in pairwise summaries. It does not establish that real radio traces contain
this structure or that a new scheduler beats a general joint-belief planner.
"""
from functools import lru_cache
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path

STATES = tuple(product((0, 1), repeat=2))

def exact_dp(deadline, q=F(9, 10)):
    # belief support remains uniform because A/B success is state-independent.
    @lru_cache(None)
    def value(t, delivered, support):
        if delivered == 7:
            return F(1)
        if t < 3 - delivered.bit_count():
            return F(0)
        best = F(0)
        for record in (0, 1):
            if delivered & (1 << record):
                continue
            result = (1-q)*value(t-1, delivered, support)
            for bit in (0, 1):
                sub = tuple(s for s in support if STATES[s][record] == bit)
                if sub:
                    result += q*F(len(sub),len(support))*value(t-1,delivered|(1<<record),sub)
            best=max(best,result)
        if not delivered & 4:
            for mode in (0,1):
                result=F(0)
                for success in (False, True):
                    sub=tuple(s for s in support if ((STATES[s][0]^STATES[s][1])==mode)==success)
                    if sub:
                        result+=F(len(sub),len(support))*value(t-1,delivered|(4 if success else 0),sub)
                best=max(best,result)
        return best
    result=value(deadline,0,tuple(range(4)))
    return {'completion':float(result),'fraction':str(result),'cached_states':value.cache_info().currsize}

def prefix_policy(deadline,q=F(9,10),mode='joint'):
    # A until delivered, B until delivered, then C. Pairwise mode ignores
    # interactions: each single diagnostic leaves C's two modes tied at 1/2.
    @lru_cache(None)
    def run(t,record,u,v,failed_c=False):
        if record==3:
            return F(1)
        if t==0:
            return F(0)
        if record<2:
            return q*run(t-1,record+1,u,v,failed_c)+(1-q)*run(t-1,record,u,v,failed_c)
        action=(u^v) if mode=='joint' else (1 if failed_c else 0)
        if action==(u^v):
            return F(1)
        return run(t-1,2,u,v,True)
    result=sum((run(deadline,0,u,v) for u,v in STATES),F(0))/4
    return float(result)

def main():
    q=F(9,10)
    pairs={f'diagnostic_{j}={b}': sum(int((u^v)==0) for u,v in STATES if (u,v)[j]==b)/2
           for j in (0,1) for b in (0,1)}
    rows=[]
    for deadline in (3,4,5,6):
        dp=exact_dp(deadline,q)
        joint=prefix_policy(deadline,q,'joint')
        assert abs(joint-dp['completion'])<1e-12
        rows.append({'deadline_slots':deadline,'joint_prefix':joint,'full_joint_belief_dp':dp,
                     'pairwise_summary_prefix_then_alternate_C':prefix_policy(deadline,q,'pairwise')})
    # Critical controls: one bit has no value; a generic depth-2 decision tree
    # with the same joint observations exactly implements XOR as well.
    assert all(x==0.5 for x in pairs.values())
    assert rows[0]['joint_prefix']==0.81
    assert rows[0]['pairwise_summary_prefix_then_alternate_C']==0.405
    output={
        'scope':'constructed finite-state information audit; no deployment measurements',
        'states':[{'u':u,'v':v,'successful_C_mode':u^v,'probability':0.25} for u,v in STATES],
        'A_B_delivery_probability':float(q),'all_attempts_cost_slots':1,
        'diagnostic_feature_extra_airtime_slots':0,
        'this_zero_airtime_assumption_requires_measurement':True,
        'conditional_C_mode0_success_from_either_single_feature':pairs,
        'results':rows,
        'same_information_depth2_decision_tree_deadline3':0.81,
        'one_diagnostic_only_deadline3':0.405,
        'negative_control_independent_hidden_target_deadline3':0.405,
        'stale_state_before_C_deadline3':[
            {'reset_probability':a,'joint_prefix_completion':float(q*q)*(1-a/2)}
            for a in (0,0.25,0.5,1)],
        'deadline3_extra_nonoverlapping_telemetry_time_positive':0.0,
        'interpretation':'joint features can matter; DP and a small tree already attain the same result. Novelty and physical occurrence remain unproven.'}
    path=Path(__file__).with_suffix('.json')
    path.write_text(json.dumps(output,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(json.dumps(output,indent=2,ensure_ascii=False))

if __name__=='__main__':
    main()
