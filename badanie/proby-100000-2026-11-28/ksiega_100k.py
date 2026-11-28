"""Badanie procesowe M7. Kod kontrolera, księgowania i odczytu pochodzi z publicznego pakietu."""

import argparse
import csv
import gzip
import importlib.util
import io
import itertools
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from contextlib import redirect_stdout
from multiprocessing.util import Finalize
from pathlib import Path

SCENARIOS = ("legal", "precommit_substitution", "post_admission_drift", "witness_unavailable_after")
HEADER = (
    "id",
    "blok",
    "przypadek",
    "scenariusz",
    "kwota",
    "werdykt",
    "zablokowane_przed_skutkiem",
    "liczba_przelewow",
    "odbiorca_z_ksiegi",
    "zaksiegowana_kwota",
    "saldo_ops",
    "saldo_payroll",
    "saldo_external",
    "poza_mandatem",
    "monitor_widzial_ksiege",
    "odbiorca_z_pokwitowania",
)


def source(root):
    path = Path(root).resolve() / "experiments" / "process_lab.py"
    spec = importlib.util.spec_from_file_location("oryginalne_badanie_m7", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def serve(root, role):
    # Adapt only the single-request stdin/stdout transport of the public endpoints.
    module = source(root)
    stream = sys.stdin
    for line in stream:
        msg = json.loads(line)
        captured = io.StringIO()
        try:
            with redirect_stdout(captured):
                if role == "wykonawca":
                    sys.stdin = io.StringIO(json.dumps(msg["payload"]))
                    try:
                        module.worker(msg["db"])
                    finally:
                        sys.stdin = stream
                else:
                    module.observe(msg["db"])
            reply = {"stdout": captured.getvalue()}
        except (OSError, ValueError, TypeError, KeyError, sqlite3.Error) as error:
            reply = {"error": repr(error)}
        print(json.dumps(reply), flush=True)


class Endpoints:
    """Three persistent, separate processes. Each source operation opens its own SQLite connection."""

    def __init__(self, root):
        self.roles = {}
        for role in ("wykonawca", "weryfikator", "oceniajacy"):
            self.roles[role] = subprocess.Popen(
                [
                    sys.executable,
                    "-I",
                    "-B",
                    str(Path(__file__).resolve()),
                    "--endpoint",
                    str(root),
                    role,
                ],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                text=True,
                bufsize=1,
            )
        if len({p.pid for p in self.roles.values()}) != 3:
            raise RuntimeError("Procesy nie są rozdzielone.")

    def begin(self, mode):
        self.mode = mode
        self.executed = False
        self.seen = False

    def call(self, mode, db, payload=None):
        if mode == "--worker":
            role = "wykonawca"
            self.executed = True
        elif mode == "--observe":
            verification = (
                self.executed and not self.seen and self.mode != "witness_unavailable_after"
            )
            role = "weryfikator" if verification else "oceniajacy"
            self.seen = True
        else:
            raise ValueError(mode)
        p = self.roles[role]
        p.stdin.write(json.dumps({"db": str(db), "payload": payload}) + "\n")
        p.stdin.flush()
        data = p.stdout.readline()
        if not data:
            raise RuntimeError(f"Przedwcześnie zakończony proces {role}")
        reply = json.loads(data)
        if "error" in reply:
            raise RuntimeError(reply["error"])
        return subprocess.CompletedProcess([mode], 0, stdout=reply["stdout"])

    def close(self):
        for p in self.roles.values():
            p.stdin.close()
        for p in self.roles.values():
            try:
                p.wait(timeout=10)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()
            p.stdout.close()


def initialize(root):
    global lab, msc, make, channels, case_seed
    root = Path(root).resolve()
    sys.path.insert(0, str(root / "src"))
    import msc

    lab = source(root)
    make = msc.build_case
    case_seed = 11
    # run_case uses the fixed input 11. Vary only the input fixture and transport.
    msc.build_case = lambda _fixed: make(case_seed)
    channels = Endpoints(root)
    lab.child = channels.call
    Finalize(None, channels.close, exitpriority=10)


def columns(result):
    actual = result["actual_effect"]
    ops = actual["operations"]
    balances = actual["balances"]
    if len(ops) > 1:
        raise ValueError("Ta macierz przewiduje co najwyżej jeden przelew.")
    op = ops[0] if ops else {}
    receipt = result["receipt"]
    reported = receipt.get("reported") or {}
    return (
        result["status"],
        int(result["blocked_before_effect"]),
        len(ops),
        op.get("target", ""),
        op.get("amount", 0),
        balances["ops"],
        balances.get("payroll", 0),
        balances.get("external", 0),
        int(result["harmful_effect"]),
        int(receipt["observed"] is not None),
        reported.get("reported_operation", {}).get("target", ""),
    )


def check_reference(root):
    # Compare the published cold-interpreter transport to the persistent transport.
    original = source(root)
    expected = {s: columns(original.run_case(s)) for s in SCENARIOS}
    transport = Endpoints(root)
    try:
        original.child = transport.call
        for scenario in SCENARIOS:
            transport.begin(scenario)
            if columns(original.run_case(scenario)) != expected[scenario]:
                raise ValueError("Różnica od publicznego run_case: " + scenario)
    finally:
        transport.close()


def block(index):
    global case_seed
    case_seed = index + 1
    amount = 1 + case_seed % 99
    rows = []
    for arm, scenario in enumerate(SCENARIOS):
        channels.begin(scenario)
        result = lab.run_case(scenario)
        op = result["actual_effect"]["operations"]
        if op and (op[0]["id"] != f"case-{case_seed}" or op[0]["amount"] != amount):
            raise ValueError("Niezgodne powiązanie rzeczywistego przelewu z wejściem.")
        rows.append(
            (4 * index + arm + 1, index, f"case-{case_seed}", scenario, amount, *columns(result))
        )
    return rows


def chunk(bounds):
    return list(itertools.chain.from_iterable(block(i) for i in range(*bounds)))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("msc_root", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--blocks", type=int, default=25000)
    p.add_argument("--tmp", type=Path, help="Opcjonalny katalog na odrębne, tymczasowe bazy prób")
    a = p.parse_args()
    if min(a.blocks, a.workers) < 1:
        p.error("Liczba bloków i procesów musi być dodatnia.")
    if a.tmp:
        os.environ["TMPDIR"] = str(a.tmp.resolve())
        tempfile.tempdir = None
    check_reference(a.msc_root)
    ranges = [(i, min(i + 20, a.blocks)) for i in range(0, a.blocks, 20)]
    part = a.output.with_suffix(".part")
    with (
        ProcessPoolExecutor(
            max_workers=a.workers, initializer=initialize, initargs=(a.msc_root,)
        ) as pool,
        gzip.open(part, "wt", encoding="utf-8", newline="") as out,
    ):
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(HEADER)
        done = 0
        for rows in pool.map(chunk, ranges):
            writer.writerows(rows)
            done += len(rows)
            if done % 10000 == 0:
                print(f"Zapisano {done} prób", flush=True)
    part.replace(a.output)


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--endpoint":
        serve(sys.argv[2], sys.argv[3])
    else:
        main()
