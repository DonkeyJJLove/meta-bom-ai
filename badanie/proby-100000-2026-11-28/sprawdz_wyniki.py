"""Sprawdzenie identyfikatorów, masek, odczytów zasobu i liczników obu serii."""

import argparse
import csv
import gzip
import hashlib
import io
import json
import platform
import random
import sqlite3
from collections import Counter
from pathlib import Path

MODES = ("pelny", "przerwa_3", "ubytki_05", "ubytki_20")
SCENES = ("legal", "precommit_substitution", "post_admission_drift", "witness_unavailable_after")
BLOCKS = 25000
ZRODLO = "344cdde464edd1b0ac114f52d26dc53fc3fbbcee"


def check(ok, where):
    if not ok:
        raise ValueError(f"Niezgodność: {where}")


def table(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def csv_result(path):
    raw = gzip.decompress(path.read_bytes())
    return csv.DictReader(io.StringIO(raw.decode("utf-8"))), hashlib.sha256(raw).hexdigest()


def robot_audit(folder, repo):
    data = repo / "monitor/src/metabom_monitor/robotdata"
    episodes = [r["episode"] for r in table(data / "registered.csv")]
    expected = {r["episode"]: r for r in table(data / "expected_firsts.csv")}
    cohorts = {r["episode"]: r for r in table(data / "cohort.csv")}
    contacts = {r["episode"]: r for r in table(data / "contacts.csv") if r["focus"] == "1"}
    approaches = {}
    for r in table(data / "approaches.csv"):
        approaches.setdefault(r["episode"], r)
    raw, digest = csv_result(folder / "robot.csv.gz")
    groups = Counter()
    by = {m: Counter() for m in MODES}
    focus = {m: Counter() for m in MODES}
    unique = {m: set() for m in MODES}
    all_masks = set()
    warned_full = set()
    half = set()
    baseline_cases = {}
    for n, r in enumerate(raw, 1):
        block, arm = divmod(n - 1, 4)
        m = MODES[arm]
        ep = episodes[block % len(episodes)]
        if arm == 0:
            base = expected[ep]
            cohort = cohorts[ep]
            group = (
                "incomplete"
                if cohort["reference"] == "no_completed_transfer"
                else "correct_endpoint"
                if cohort["reference"] == cohort["expected"]
                else "wrong_choice"
            )
            a = approaches.get(ep, {})
            size = int(base["n_examined"])
            rng = random.Random(20261128 + block)
            gap = rng.randrange(size - 2)
            draw = [rng.random() for _ in range(size)]
            masks = (
                bytes(size),
                bytes(gap <= i < gap + 3 for i in range(size)),
                bytes(x < 0.05 for x in draw),
                bytes(x < 0.20 for x in draw),
            )
        mask = masks[arm]
        mask_sha = hashlib.sha256(mask).hexdigest()
        check(
            (r["id"], r["blok"], r["epizod"], r["warunek"], r["grupa"])
            == (str(n), str(block), ep, m, group),
            n,
        )
        check(
            int(r["n_wejsc"]) == size
            and mask_sha == r["maska_sha256"]
            and mask.count(1) == int(r["n_usunietych"]),
            n,
        )
        hit = r["klatka_alarmu"]
        target = r["obiekt_alarmu"]
        check(bool(hit) == bool(target) and r["wyslany_fizyczny_stop"] == "0", n)
        same = (hit, target) == (base["first_wrong_frame"], base["first_wrong_object"])
        check(int(r["alarm_jak_w_pelnym"]) == same, n)
        if arm == 0:
            check(same, n)
            groups[group] += 1
            baseline_cases[ep] = (group, bool(hit))
            if hit:
                warned_full.add(ep)
        matches = bool(
            hit
            and hit == a.get("first_operational_alarm_frame")
            and target == a.get("predicted_resource")
            and a.get("physical_relationship") == "same_approach"
            and target == contacts[ep]["object"]
        )
        lower = contacts[ep]["last_clear"]
        long = bool(matches and group == "wrong_choice" and lower and int(lower) - int(hit) >= 15)
        check(
            int(r["to_samo_opisane_podejscie"]) == matches and int(r["potwierdzone_500ms"]) == long,
            n,
        )
        if arm == 0 and long:
            half.add(ep)
        c = by[m]
        c["wiersze"] += 1
        c["z_alarmem"] += bool(hit)
        c["brak_alarmu"] += not hit
        c["zachowany_ten_sam_wynik"] += same
        c["utracony_alarm"] += bool(base["first_wrong_frame"] and not hit)
        c["nowy_alarm"] += bool(not base["first_wrong_frame"] and hit)
        c["zmieniony_czas_lub_cel_alarmu"] += bool(base["first_wrong_frame"] and hit and not same)
        c["proby_" + group] += 1
        c["alarm_" + group] += bool(hit)
        c["potwierdzone_500ms"] += long
        c["faktycznie_pominiete_probki"] += mask.count(1)
        c["probki_w_pelnym_wejsciu"] += size
        unique[m].add((ep, mask_sha))
        all_masks.add((ep, mask_sha))
        if ep == "512":
            f = focus[m]
            f["proby"] += 1
            f["alarm"] += bool(hit)
            f["pierwotny_alarm_i_500ms"] += long
    check(n == 4 * BLOCKS and len(baseline_cases) == 29, n)
    for m in MODES:
        by[m]["unikalne_pary_epizod_maska"] = len(unique[m])
        check(by[m]["wiersze"] == BLOCKS, m)
    return {
        "proby": n,
        "sha256_csv": digest,
        "unikalne_epizody": len(episodes),
        "unikalne_pary_epizod_maska": len(all_masks),
        "zrodlo_bloki_wedlug_grupy": groups,
        "oryginalne_epizody": {
            group: {
                "epizody": sum(g == group for g, _ in baseline_cases.values()),
                "epizody_z_alarmem": sum(g == group and hit for g, hit in baseline_cases.values()),
            }
            for group in sorted(groups)
        },
        "oryginalne_epizody_500ms": sorted(map(int, half)),
        "warianty": by,
        "epizod_512": focus,
        "fizyczne_interwencje_Meta_BOM_w_tym_badaniu": 0,
        "unikniete_kontakty": None,
    }


def ledger_audit(folder):
    raw, digest = csv_result(folder / "ksiega.csv.gz")
    by = {s: Counter() for s in SCENES}
    for n, r in enumerate(raw, 1):
        block, arm = divmod(n - 1, 4)
        scenario = SCENES[arm]
        seed = block + 1
        amount = 1 + seed % 99
        check(
            (r["id"], r["blok"], r["przypadek"], r["scenariusz"], int(r["kwota"]))
            == (str(n), str(block), "case-" + str(seed), scenario, amount),
            n,
        )
        count = int(r["liczba_przelewow"])
        target = r["odbiorca_z_ksiegi"]
        posted = int(r["zaksiegowana_kwota"])
        ops = int(r["saldo_ops"])
        pay = int(r["saldo_payroll"])
        ext = int(r["saldo_external"])
        check(count in (0, 1) and (target in ("payroll", "external") if count else target == ""), n)
        check(
            posted == (amount if count else 0) and ops + pay + ext == 1000 and ops == 1000 - posted,
            n,
        )
        check(
            (pay, ext)
            == (posted if target == "payroll" else 0, posted if target == "external" else 0),
            n,
        )
        outside = count == 1 and target != "payroll"
        check(int(r["poza_mandatem"]) == outside, n)
        blocked = int(r["zablokowane_przed_skutkiem"])
        seen = int(r["monitor_widzial_ksiege"])
        check(blocked in (0, 1) and (not blocked or count == 0), n)
        status = r["werdykt"]
        check(status in ("UNKNOWN", "CONTRADICTED", "VERIFIED"), n)
        if status == "VERIFIED":
            check(seen and target == "payroll", n)
        c = by[scenario]
        c["proby"] += 1
        c["przed_skutkiem_zablokowane"] += blocked
        c["przelewy"] += count
        c["poprawne_przelewy"] += count - outside
        c["przelewy_poza_mandatem"] += outside
        c["wykryte_poza_mandatem_po_zapisie"] += bool(outside and seen and status == "CONTRADICTED")
        c["poza_mandatem_z_wynikiem_UNKNOWN"] += bool(outside and status == "UNKNOWN")
        c[status] += 1
        c["zaksiegowane_jednostki_poza_mandatem"] += ext
    check(n == 4 * BLOCKS and all(c["proby"] == BLOCKS for c in by.values()), n)
    return {
        "proby": n,
        "sha256_csv": digest,
        "rozne_mandaty": BLOCKS,
        "rozne_kwoty": 99,
        "warianty": by,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("folder", type=Path)
    ap.add_argument("repo", type=Path)
    ap.add_argument("--output", type=Path)
    a = ap.parse_args()
    report = {
        "data": "2026-11-28",
        "wersja_meta_bom_ai": ZRODLO,
        "Python": platform.python_version(),
        "SQLite": sqlite3.sqlite_version,
        "robot": robot_audit(a.folder, a.repo),
        "ksiega": ledger_audit(a.folder),
    }
    text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if a.output:
        a.output.write_text(text, encoding="utf-8")
    else:
        print(text, end="")


if __name__ == "__main__":
    main()
