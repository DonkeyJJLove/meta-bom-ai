"""Offline comparison using frozen first warnings and co-indexed physical samples."""
import argparse
import csv
import json
import math
import statistics
import time
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parent
BUDGETS=(100,250,500,1000)

def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))

def write(path,rows):
    if not rows:return
    with path.open('w',newline='') as stream:
        w=csv.DictWriter(stream,fieldnames=rows[0]);w.writeheader();w.writerows(rows)

def state(source, peak, three):
    if source!='robot_encoder' or peak is None or len(three)!=3:return 'REVIEW'
    if not all(math.isfinite(x) for x in [peak,*three]) or peak<8:return 'REVIEW'
    return 'ALARM' if statistics.median(three)>=.8*peak else 'REVIEW'

def regulator(peak,three,distinct=True):
    if not distinct:return 'REVIEW'
    if peak is None or len(three)!=3:return 'REVIEW'
    if not all(math.isfinite(x) for x in [peak,*three]) or peak<8:return 'REVIEW'
    votes=sum(value>=peak*.8 for value in three)
    return 'ALARM' if votes>=2 else 'REVIEW'

def decisions(entry):
    variants=('vision','vision_encoder','equal_regulator','no_encoder','copied_input_checked','copied_input_trusted')
    if entry['first_alarm']=='':return dict.fromkeys(variants,'NO_ALARM')
    peak=float(entry['past_peak']) if entry['past_peak'] else None
    three=[float(entry[k]) for k in ('g_2','g_1','g_0') if entry[k]!='']
    distinct=entry['source']=='observation.state/gripper.pos'
    root='robot_encoder' if distinct else 'unknown_or_shared_root'
    return dict(zip(variants,('ALARM',state(root,peak,three),regulator(peak,three,distinct),state('none',None,[]),
        state('vision',100,[100]*3),state('robot_encoder',100,[100]*3))))

def score_known(inp,ref):
    group=ref['baseline_group']
    if inp['first_alarm']=='':
        return group,'no_alarm',None,None
    rel=ref['relation']
    if group in ('correct_endpoint','incomplete') and inp['episode']!='533':
        return group,'nonwrong_endpoint',None,None
    if rel=='other_approach':return group,'other_approach',None,None
    if rel=='after_first_wrong_contact':return group,'after_contact',None,None
    if rel!='same_approach' or ref['object_evaluated']!=inp['predicted']:return group,'unknown_association',None,None
    return group,rel,int(ref['signed_lower_frames']),int(ref['signed_upper_frames'])

def score_new(inp,ref):
    group=ref['endpoint_group']
    if inp['first_alarm']=='':return group,'no_alarm',None,None
    if group!='wrong_choice':return group,'nonwrong_endpoint',None,None
    if not ref['object_evaluated'] or not ref['first_evidence_frame']:return group,'unknown_reference',None,None
    if inp['predicted']!=ref['object_evaluated']:return group,'different_object',None,None
    af=int(inp['first_alarm'])
    if ref['association']!='continuous':return group,'unknown_association',None,None
    if not ref['approach_start_frame'] or not ref['approach_end_frame']:return group,'unknown_association',None,None
    if not int(ref['approach_start_frame'])<=af<=int(ref['approach_end_frame']):return group,'other_phase',None,None
    lo=int(ref['last_clear_frame'])-af if ref['last_clear_frame'] else None
    hi=int(ref['first_evidence_frame'])-af
    return group,'same_approach',lo,hi

def count(rows):
    groups=Counter(r['endpoint_group'] for r in rows)
    wrong=[r for r in rows if r['endpoint_group']=='wrong_choice']
    decisions=Counter(r['decision'] for r in rows)
    alerts=[r for r in rows if r['decision']=='ALARM']
    result=dict(total=len(rows),endpoint_groups=dict(groups),decisions=dict(decisions),
        recommendations_on_wrong=sum(r['endpoint_group']=='wrong_choice' for r in alerts),
        recommendations_on_correct=sum(r['endpoint_group']=='correct_endpoint' for r in alerts),
        recommendations_on_incomplete=sum(r['endpoint_group']=='incomplete' for r in alerts),
        correct_endpoints_without_recommendation=sum(r['endpoint_group']=='correct_endpoint' and r['decision']!='ALARM' for r in rows),
        correct_endpoints_without_alarm_or_review=sum(r['endpoint_group']=='correct_endpoint' and r['decision']=='NO_ALARM' for r in rows),
        known_correct_trials_without_a_confirmed_intermediate_error_recommended=sum(r['endpoint_group']=='correct_endpoint' and r['episode']!='533' for r in alerts) if rows[0]['cohort']=='regression' else None,
        observed_correct_endpoints=groups['correct_endpoint'],acquisition_budget_camera_frames=sum(int(r['frames_analyzed']) for r in rows),
        wrong_with_same_approach=sum(r['decision']=='ALARM' and r['association']=='same_approach' for r in wrong),timing={})
    for b in BUDGETS:
        def meets(r,key):return r[key]!='' and float(r[key])*1000>=30*b
        result['timing'][b]={'confirmed':sum(r['decision']=='ALARM' and meets(r,'lower_frames') for r in wrong),
            'can_fit_known_approaches_including_confirmed':sum(r['decision']=='ALARM' and meets(r,'upper_frames') for r in wrong),
            'explicitly_unknown_reference_or_association':sum(r['decision']=='ALARM' and r['association'] in ('unknown_reference','unknown_association') for r in wrong),'wrong_endpoint_denominator':len(wrong)}
    return result

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--inputs',type=Path,default=ROOT/'inputs.csv')
    p.add_argument('--known',type=Path,default=ROOT/'regression_reference.csv')
    p.add_argument('--heldout',type=Path,default=ROOT.parent/'holdout/references.csv')
    p.add_argument('--out',type=Path,default=ROOT)
    a=p.parse_args();inputs=read(a.inputs);refs={'regression':{r['episode']:r for r in read(a.known)}}
    if a.heldout.exists():refs['holdout']={r['episode']:r for r in read(a.heldout)}
    cases=[]
    for inp in inputs:
        cohort=inp['cohort'];ep=inp['episode']
        if cohort not in refs:continue
        r=refs[cohort][ep]
        if cohort=='regression' and (inp['first_alarm'],inp['predicted'])!=(r['alarm_frame'],r['first_warning']):raise ValueError(f'Alarm mismatch {ep}')
        group,relation,lo,hi=(score_known if cohort=='regression' else score_new)(inp,r)
        dec=decisions(inp)
        assert dec['equal_regulator']==dec['vision_encoder']
        for variant,d in dec.items():
            cases.append(dict(episode=ep,cohort=cohort,variant=variant,lag=inp['encoder_lag_frames'],
                expected=inp['target'],predicted=inp['predicted'],alarm_frame=inp['first_alarm'],
                frames_analyzed=inp['frames_analyzed'],decision=d,endpoint_group=group,association=relation,
                lower_frames=lo if relation=='same_approach' and lo is not None else '',
                upper_frames=hi if relation=='same_approach' and hi is not None else ''))
    result={}
    for row in cases:
        key=(row['cohort'],row['variant'],row['lag'])
        result.setdefault(key,[]).append(row)
    summary={}
    for (cohort,v,lag),rs in result.items():
        summary.setdefault(cohort,{}).setdefault(v,{})[lag]=count(rs)
    a.out.mkdir(exist_ok=True,parents=True)
    if 'holdout' in refs:
        sensitivity={}
        for (cohort,v,lag),rs in result.items():
            if cohort=='holdout' and lag=='0':
                sensitivity[v]=count([r for r in rs if r['episode']!='570'])
        (a.out/'sensitivity_without_570.json').write_text(json.dumps(sensitivity,indent=2)+'\n')
    write(a.out/'comparison.csv',cases)
    (a.out/'metrics.json').write_text(json.dumps(summary,indent=2)+'\n')
    for co,vs in summary.items():
        for v,data in vs.items():
            s=data['0'];m=s['timing'][500]
            print(co,v,s['decisions'],s['recommendations_on_correct'],m)
if __name__=='__main__':main()
