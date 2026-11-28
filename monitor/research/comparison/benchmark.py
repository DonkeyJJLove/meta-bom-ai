"""Local cost of two arithmetic predicates on identical ready-in-memory inputs only."""
import json, statistics, time
from pathlib import Path
from evaluate import read, state, regulator
ROOT=Path(__file__).resolve().parent
cases=read(ROOT/'inputs.csv')
inputs=[(float(r['past_peak']),[float(r[k]) for k in ('g_2','g_1','g_0')]) for r in cases if r['encoder_lag_frames']=='0' and r['past_peak']]
def collect(fn):
    runs=[]
    for j in range(15):
        t=time.perf_counter_ns()
        for _ in range(1000):
            for peak,three in inputs:fn(peak,three)
        runs.append((time.perf_counter_ns()-t)/(1000*len(inputs)))
    return round(statistics.median(runs),2)
if __name__=='__main__':
    out={'rows_per_cycle':len(inputs),'rounds':15,'cycles_per_round':1000,
        'median_ns_per_predicate_including_python_call_and_loop':
        {'source_checked_gate':collect(lambda peak,three: state('robot_encoder',peak,three)),
         'plain_regulator_trusted_encoder':collect(regulator)},
        'scope':'Cached scalar inputs only. No exposure, acquisition, detection, I/O, full Meta-BOM serialization, actuation or brake.'}
    print(json.dumps(out,indent=2));(ROOT/'cost.json').write_text(json.dumps(out,indent=2)+'\n')
