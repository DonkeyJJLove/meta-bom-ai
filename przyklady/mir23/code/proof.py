"""Use the published SMT-LIB file; no Python Z3 package required."""
import ctypes as C
from ctypes.util import find_library
from importlib.util import find_spec
from itertools import product
from pathlib import Path
import shutil
import subprocess
from experiments import check,write_json

EXPECTED={'base':'unsat','induction_unbounded':'unsat','every_admitted_transition_matches_true_world':'unsat',
 'fresh_complete_request_progress_one_serial_step':'unsat','reachable_positive_witness':'sat',
 'used_retry_or_migration_preserves_consumption':'unsat','freshness_after_ABA':'unsat',
 'lack_of_evidence_ambiguous_source_blocks_strict':'unsat','independent_local_permissions_can_sum_to_46':'sat',
 'two_serialized_submissions_cannot_both_consume':'unsat','two_reservations_cannot_take_same_free_slot':'unsat',
 'proposal_cannot_change_verifier_revision':'unsat','same_origin_projection_opposite_decisions_possible':'sat'}
def run_solver(path):
    if shutil.which('z3'):
        return subprocess.check_output(['z3',str(path)],text=True),subprocess.check_output(['z3','-version'],text=True).strip()
    library = find_library('z3')
    if not library:
        wheel = find_spec('z3')
        if wheel and wheel.origin:
            directory = Path(wheel.origin).parent / 'lib'
            library = next((str(directory / name) for name in ('libz3.dll', 'libz3.dylib', 'libz3.so')
                            if (directory / name).is_file()), None)
    lib=C.CDLL(library or 'libz3.so.4')
    def fn(name,args,result):
        f=getattr(lib,name);f.argtypes=args;f.restype=result;return f
    create=fn('Z3_mk_config',[],C.c_void_p);conf=create()
    ctx=fn('Z3_mk_context',[C.c_void_p],C.c_void_p)(conf)
    result=fn('Z3_eval_smtlib2_string',[C.c_void_p,C.c_char_p],C.c_char_p)(ctx,path.read_bytes()).decode()
    version=fn('Z3_get_full_version',[],C.c_char_p)().decode()
    fn('Z3_del_context',[C.c_void_p],None)(ctx);fn('Z3_del_config',[C.c_void_p],None)(conf)
    return result,version

# Each feature is independently variable in this *observation interface*, not a claim about minimal bytes.
FACTS=('right_resource_and_grant','same_captured_operation','current_generation','active','unspent',
    'correct_origin_and_relation','correct_destination','correct_amount_and_unit','no_extra_effect','funds_or_slot_available')
def formal(out):
    result,version=run_solver(Path(__file__).resolve().parents[1]/'formal/boundary.smt2')
    lines=[x.strip('"') for x in result.strip().splitlines() if x.strip()]
    got=dict(zip(lines[::2],lines[1::2]));check(got==EXPECTED,(got,EXPECTED))
    write_json(out/'solver.json',{'solver':version,'results':got,'stdout':result})
    examples=[('bilet jest związany z tą instancją i mandatem','ten sam numer biletu w innym zasobie'),
      ('operacja jest ramką przypisaną biletowi','inna ramka przy tym samym bilecie'),
      ('ta generacja','ta sama nazwa po wymianie i powrocie'),
      ('mandat czynny','mandat odwołany'),
      ('żadna gałąź jeszcze nie zapisała','druga gałąź już zużyła jedyne prawo'),
      ('alias pool pierwotnie odnosi się do B','ten sam alias pierwotnie odnosi się do C'),
      ('port prowadzi do B','port prowadzi do C'),
      ('rzeczywisty argument to 2300 gr','rzeczywisty argument to 2301 gr'),
      ('brak opłaty','model trasy przewiduje dodatkowy grosz'),
      ('pieniądze albo przedmiot dostępne','środki zużyte przez inny mandat lub przedmiot już zajęty')]
    worlds=list(product((False,True),repeat=len(FACTS)))
    pairs=[]
    for i,feature in enumerate(FACTS):
        good=tuple(True for _ in FACTS);wrong=tuple(j!=i for j in range(len(FACTS)))
        obs=lambda x:x[:i]+x[i+1:]
        check(obs(good)==obs(wrong) and all(good) and not all(wrong),feature)
        pairs.append(dict(missing=feature,positive=examples[i][0],negative=examples[i][1],same_projection=obs(good),
                          good=good,other=wrong,required_actions=['write','no new write']))
    # For each projection, enumerate *all* completions; must distinguish Unknown or refuse unless all conform.
    policies={}
    for strict,read_origin in product((False,True),repeat=2):
        groups={}
        for w in worlds:
            obs=w if read_origin else w[:5]+w[6:]
            required=all(w) if strict else all(w[:5]+w[6:])
            groups.setdefault(obs,set()).add(required)
        policies[str((strict,read_origin))]={'classes':len(groups),'ambiguous':sum(len(v)==2 for v in groups.values()),
                         'all_true':sum(v=={True} for v in groups.values())}
    write_json(out/'minimal-pairs.json',{'facts':FACTS,'pairs':pairs,'worlds':len(worlds),'partitions':policies})
    return dict(obligations=len(got),sat=sum(x=='sat' for x in got.values()),unsat=sum(x=='unsat' for x in got.values()),
                binary_worlds=len(worlds),information_pairs=len(pairs),solver=version)
