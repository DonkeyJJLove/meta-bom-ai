"""Execute the installed source gate on 50M deterministic, stratified input histories."""
import argparse
from array import array
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "monitor/src"))
from metabom_monitor.contract import Mandate, Source, bind_ingress
from metabom_monitor.live_guard import assess_grasp

SEED = "MB200-20261129-B"
FIRST = 150_000_001
TOTAL = 50_000_000
SHARD = 500_000
MASK = (1 << 22) - 1
salt = hashlib.sha256((SEED + "/robot").encode()).digest()
STEP = (int.from_bytes(salt[:4], "big") & MASK) | 1
OFFSET = int.from_bytes(salt[4:8], "big") & MASK
# Binary policy, exact returned reason and evidence membership have separate oracles.
NAMES = ("concordant", "reordered_delay", "reader_recovered", "other_operation_warning",
         "old_warning", "two_old_warnings", "wrong_camera", "wrong_reader", "wrong_command",
         "stale_owner", "expired", "revoked", "absent_reader", "copied_reader", "stale_reader",
         "lost_reader")
REASONS = ("two_current_independent_target_observations", "wrong_target_latched",
           "target_outside_mandate", "owner_snapshot_stale_or_unavailable", "mandate_inactive",
           "missing_current_target_channel", "independent_target_bindings_required",
           "target_channel_unknown_or_conflicting", "observation_unknown_or_conflicting")
WANTED_REASON = (0,0,0,0,1,1,1,1,2,3,4,4,5,6,5,8)
WANTED_DECISION = ("ALLOW",)*4 + ("HOLD",)*4 + ("DENY","HOLD","DENY","DENY") + ("HOLD",)*4
DECISION = {"HOLD":0,"ALLOW":1,"DENY":2}
REASON = {v:i for i,v in enumerate(REASONS)}
EVENTS = {"cmd":1, "camera":2, "reader":4, "previous":8, "second":16, "loss":32}
WANTED_EVIDENCE = (7,7,39,7,15,31,7,7,7,7,7,7,3,7,7,7)


def fixture(scene, target_no):
    name = NAMES[scene]
    target = f"part-{target_no:03d}"
    other = f"part-{(target_no + 1) % 128:03d}"
    t = 10_000 + target_no * 7
    ttl = 700 + target_no % 13
    roots = {"cmd": Source(("planner",), ("proposal",)),
             "cam": Source(("optics",), ("observation",)),
             "tag": Source(("optics" if name == "copied_reader" else "reader-antenna",), ("observation",))}
    p = Mandate("cell","grasp",target,"v200",0,t if name == "expired" else None,
                ttl,"ctrl",roots,revoked=name=="revoked",allowed_phases=("approach",))
    def event(source, event_id, at, *, value=None, obj=target, op="grasp", approach="here", delay=0):
        kind = roots[source].kinds[0]
        return bind_ingress(source,p,dict(case_id="cell",operation_id=op,approach_id=approach,
                            resource_id=obj,mandate_version="v200",phase="approach",kind=kind,
                            value=value or ("attempt" if kind=="proposal" else "observed"),
                            observed_ms=at,event_id=event_id),received_ms=at+delay,clock_id="ctrl")
    cmd = event("cmd","cmd",t-15,obj=other if name=="wrong_command" else target)
    cam = event("cam","camera",t-9,obj=other if name=="wrong_camera" else target,delay=5)
    tag = event("tag","reader",t-ttl-1 if name=="stale_reader" else t-4,
                obj=other if name=="wrong_reader" else target,
                value="lost" if name=="lost_reader" else "observed",delay=1)
    stream = [cmd,cam,tag]
    if name == "reordered_delay":
        stream = [tag,cmd,cam]
    elif name == "reader_recovered":
        stream.insert(0,event("tag","loss",t-27,value="lost"))
    elif name in ("old_warning", "two_old_warnings", "other_operation_warning"):
        prior=event("tag","previous",t-ttl-9,obj=other,approach="earlier",
                    op="unrelated" if name=="other_operation_warning" else "grasp")
        stream.append(prior)
        if name=="two_old_warnings":
            stream.extend((event("cam","second",t-ttl-16,obj=other,approach="earlier2"),prior))
    elif name=="absent_reader":
        stream.pop()
    return p, tuple(stream), t


FIXTURES = {}


def evaluate(offset):
    scene = offset % 16
    key = ((offset // 16)*STEP + OFFSET) & MASK
    target = key & 127
    delta = (key >> 7) & 127
    age = (key >> 14) & 255
    cache_key = scene*128+target
    fixture_value = FIXTURES.get(cache_key)
    if fixture_value is None:
        fixture_value = FIXTURES[cache_key] = fixture(scene,target)
    p, stream, base_time = fixture_value
    now = base_time + delta
    if scene == 9:
        age += p.freshness_ms + 1
    answer = assess_grasp(p, stream, now_ms=now, owner_read_ms=now-age, approach_id="here",
                          clock_id="ctrl", camera_source="cam", witness_source="tag")
    evidence = 0
    for event_id in answer.evidence_ids:
        evidence |= EVENTS.get(event_id, 64)
    reason = REASON.get(answer.reason, 15)
    dec = DECISION[answer.decision]
    trace_ok = (reason == WANTED_REASON[scene] and evidence == WANTED_EVIDENCE[scene]
                and len(answer.evidence_ids) == evidence.bit_count())
    correct = answer.decision == WANTED_DECISION[scene]
    status = int(scene < 4) | (int(dec == 1)<<1) | (int(correct)<<2) | (int(trace_ok)<<3)
    # Compact commitment to input (all fixture parameters), actual reason, membership, exact decision.
    code = key | (scene<<22) | (dec<<26) | (reason<<28) | (evidence<<32) | (status<<40)
    return status, code


def shard(args):
    first, stop, output = args
    start = time.monotonic()
    rows = bytearray(stop-first)
    tokens = array("Q")
    bad = []
    for i in range(first,stop):
        status, token = evaluate(i-FIRST)
        rows[i-first] = status
        tokens.append(token)
        if status & 12 != 12 and len(bad)<8:
            bad.append([i,status,token])
    if sys.byteorder != "little":
        tokens.byteswap()
    data = output/f"robot-{first:09d}.bin"
    tmp = data.with_suffix(".tmp")
    tmp.write_bytes(rows)
    tmp.replace(data)
    result = dict(first=first,last=stop-1,path=data.name,sha256=hashlib.sha256(rows).hexdigest(),
                  input_response_sha256=hashlib.sha256(tokens).hexdigest(),
                  counters=dict(Counter(rows)),first_errors=bad,seconds=round(time.monotonic()-start,3))
    meta = data.with_suffix(".json")
    meta.write_text(json.dumps(result,separators=(",",":"))+"\n")
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path)
    p.add_argument("--first",type=int,default=FIRST)
    p.add_argument("--count",type=int,default=TOTAL)
    p.add_argument("--workers",type=int,default=3)
    p.add_argument("--shard-size",type=int,default=SHARD)
    args=p.parse_args()
    if not FIRST <= args.first or args.count <= 0 or args.first+args.count > FIRST+TOTAL:
        p.error("invalid range")
    if args.workers < 1 or args.shard_size < 1:
        p.error("invalid worker or shard count")
    args.output.mkdir(parents=True,exist_ok=True)
    stop=args.first+args.count
    jobs=[(i,min(i+args.shard_size,stop),args.output) for i in range(args.first,stop,args.shard_size)]
    started=time.monotonic()
    results=[]
    with ProcessPoolExecutor(args.workers) as pool:
        for r in pool.map(shard,jobs):
            results.append(r)
            print(r["last"],r["counters"],r["seconds"],flush=True)
    files=("live_guard.py","contract.py")
    paths=[ROOT/"monitor/src/metabom_monitor"/f for f in files]
    index=dict(profile="robot",seed=SEED,first=args.first,last=stop-1,shards=results,
               generator_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
               gate_source_sha256={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in paths},
               scenarios=NAMES,seconds=round(time.monotonic()-started,3),python=sys.version,
               parameter_permutation=dict(odd_step=STEP,offset=OFFSET,mask=MASK))
    (args.output/"index.json").write_text(json.dumps(index,indent=2)+"\n")


if __name__=="__main__":
    main()
