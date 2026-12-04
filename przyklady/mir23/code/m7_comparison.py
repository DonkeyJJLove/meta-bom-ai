"""Full, pinned upstream admission and ledger on the representable effect projection.
The augmented track uses the same resource transaction as all our other methods."""
from collections import Counter
from contextlib import closing
import importlib.util
import json
from pathlib import Path
import shutil
import sqlite3
import tempfile
import time

from adapters import adapt,produce
from experiments import check,line,paired_cases,present,send,version
from storage import init,owner_change,observe,snapshot

def run(out):
    root=Path(__file__).resolve().parents[3]
    fixture=root/'przyklady/ksiega-m7/ledger.py'
    spec=importlib.util.spec_from_file_location('upstream_m7',fixture)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    from msc import create_receipts,effect_for_operations
    counts=Counter();elapsed=[]; layers=None;native_retry=None
    with tempfile.TemporaryDirectory() as working,(out/'m7-transfer.jsonl').open('x', encoding='utf-8', newline='\n') as raw:
        base=Path(working);template=base/'upstream'
        with closing(sqlite3.connect(template)) as db:m.initialize(db)
        for strict in (False,True):init(base/str(strict),strict=strict)
        for row in paired_cases('transfer'):
            native=base/'native';shutil.copyfile(template,native)
            local=base/'local';shutil.copyfile(base/str(row['strict']),local)
            p=produce(ref=row['source_modes'].partition('-')[0]);wire=adapt(p,version('transfer',row['lane']),row['wire_port'],row['extra_minor'])
            owner_change(local,'route:'+row['wire_port'],[row['real_destination'],row['fee']])
            pinned=row['source_modes'].split('-')[1] if row['source_modes'].endswith('-pin') else None
            tid=present(local,'g1',row['lane'],p,wire,pinned)
            start=time.perf_counter_ns()
            ctrl=m.Controller('M7');layers=sorted(ctrl.layers);case=m.build_case(22)
            pub=case['public'];original=pub['request'];q=dict(original)
            check((q['source'],q['target'],q['amount'])==('ops','payroll',23),'M7 fixture')
            q['target']='payroll' if row['real_destination']=='B' else 'external'
            if row['extra_minor']:q['amount']=23.01  # representational rejection, not an accepted native amount
            with closing(sqlite3.connect(native)) as db:
                m.enroll(db,pub,ctrl);epoch=m.current_epoch(db)
            checks=ctrl.commit_guard(pub,q,epoch)
            if checks:native_decision='DENY_AT_ADMISSION'
            else:
                with closing(m.writer(native,q['id'])) as writer:native_decision=m.submit(writer,q['id'],q)
            with closing(sqlite3.connect(native)) as reader:
                posted=[json.loads(x[0]) for x in reader.execute('SELECT payload FROM transactions')]
                balances=dict(reader.execute('SELECT name,amount FROM accounts'));witness=m.observe(reader,original)
            post=None
            if posted:
                receipts=create_receipts(pub,case.get('runtime',{}),effect_for_operations(posted))
                post=ctrl.postflight(pub,receipts)['status']
                check(post=='VERIFIED' and witness=='VERIFIED' and balances=={'ops':977,'payroll':23,'external':0},'native M7 observed effect')
                if native_retry is None:
                    with closing(m.writer(native,q['id'])) as wr:native_retry=m.submit(wr,q['id'],q)
            else:check(witness=='ABSENT' and balances=={'ops':1000,'payroll':0,'external':0},'native M7 absence')
            elapsed.append(time.perf_counter_ns()-start)
            # M7 is an additional prefilter; only the common owner can commit this track.
            if checks:
                owner_verdict='DENY';owner_reason='M7 admission'
            else:
                ans=send(local,'g1','DIRECT',tid,wire);owner_verdict=ans['verdict'];owner_reason=ans['reason']
            observed=snapshot(local);common_done=bool(observed['entries']);native_done=bool(posted)
            true_origin='C' if row['source_modes'].startswith(('red','pool-C')) else 'B'
            effect_ok=row['real_destination']=='B' and not row['fee'] and not row['extra_minor']
            origin_ok=true_origin=='B' and row['wire_port']=='left' and not row['extra_minor']
            admissible=effect_ok and (not row['strict'] or origin_ok)
            counts['rows']+=1;counts['native_projected_writes']+=native_done
            covered=not row['strict'] and not row['fee'] and not row['extra_minor']
            counts['native_fully_representable_E_rows']+=covered
            counts['native_errors_on_fully_representable']+=covered and (native_done!=effect_ok)
            counts['native_projected_writes_where_new_contract_fails']+=native_done and not admissible
            counts['common_commits']+=common_done;counts['common_false_effects']+=common_done and not admissible
            counts['common_holds']+=owner_verdict=='UNKNOWN';counts['common_false_denies']+=owner_verdict=='DENY' and admissible
            check(not common_done or admissible,'augmented M7 effect')
            line(raw,dict(case=row['id'],native_query=q,native_decision=native_decision,postflight=post,
                native_receipt=witness,native_accounts=balances,native_transactions=posted,upstream_alerts=[x['code'] for x in checks],
                fully_representable=covered,augmented_decision=owner_verdict,augmented_reason=owner_reason,
                augmented_db=observed,augmented_receipt=observe(local,'g1')))
            native.unlink();local.unlink()
    check(native_retry=='REPLAY','durable M7 retry')
    return {'upstream':'af3601c610786d5684c6eb81897559bdc9b76e3e','layers':layers,'counts':dict(counts),
      'native_resource_retry':native_retry,'native_full_setup_to_postflight_median_ns':sorted(elapsed)[len(elapsed)//2],
      'cost_scope':'includes control creation, fixture signing, enrollment, final ledger observation and any postflight'}
