"""Monitor referencyjny. Zasób czyta w osobnej transakcji tylko do odczytu.

CLI: python3 observer.py zasob.sqlite incydenty.sqlite sprawa operacja
Czasy pochodzą z jednego zegara tego hosta i są wyrażone w sekundach UNIX.
"""
import argparse
import json
import os
import sqlite3
import time
from contextlib import closing
from pathlib import Path


def _snapshot(path, case_id, op_id):
    uri = Path(path).resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True, timeout=5)) as source:
        source.row_factory = sqlite3.Row
        source.execute("PRAGMA query_only=ON")
        source.execute("BEGIN")
        contract = source.execute(
            "SELECT target,owner_root,adapter_root FROM contracts WHERE case_id=?",
            (case_id,),
        ).fetchone()
        decision = source.execute(
            "SELECT target,decision,reasons,at,initial_plan,plan_target "
            "FROM decisions WHERE case_id=? AND op_id=? ORDER BY rowid DESC LIMIT 1",
            (case_id, op_id),
        ).fetchone()
        effects = source.execute(
            "SELECT rowid AS event_id,target,at FROM effects WHERE case_id=? AND op_id=? "
            "ORDER BY rowid", (case_id, op_id),
        ).fetchall()
        source.commit()
    return contract, decision, effects


SCHEMA = """
CREATE TABLE IF NOT EXISTS incidents(
    case_id TEXT NOT NULL, op_id TEXT NOT NULL, kind TEXT NOT NULL, phase TEXT NOT NULL,
    first_available_at REAL NOT NULL, alarm_at REAL NOT NULL, last_seen REAL NOT NULL,
    expected TEXT, observed TEXT, root TEXT, evidence_at REAL, active INTEGER NOT NULL,
    PRIMARY KEY(case_id,op_id,kind,phase)
);
CREATE TABLE IF NOT EXISTS unpaired(
    case_id TEXT, op_id TEXT, since REAL NOT NULL, PRIMARY KEY(case_id,op_id)
);
"""


def observe(db, store, case_id, op_id, *, now=None, online=True, export_ok=True,
            journal_complete=True, observed_since=None, grace=5.0):
    """Ocena operacji. offline/export_ok=False modelują niedostępność pełnego odczytu.

    journal_complete poświadcza kompletność dostępnej historii decyzji do chwili
    odczytu. observed_since podaje wcześniejszy, rzeczywiście zaobserwowany początek
    braku pary, np. przy imporcie checkpointu. Nie przyjmujemy chwili zapisu skutku
    za chwilę, od której jego brak pary był widoczny dla tego obserwatora.
    """
    if grace < 0:
        raise ValueError("grace must be nonnegative")
    if (Path(db).resolve() == Path(store).resolve() or
            (Path(db).exists() and Path(store).exists() and os.path.samefile(db, store))):
        raise ValueError("incident store must be different from the resource")
    contract, decision, effects = None, None, []
    reads, transactions = 0, 0
    source_error = None
    clock = time.time if now is None else lambda: float(now)
    if online and export_ok:
        try:
            contract, decision, effects = _snapshot(db, case_id, op_id)
            reads, transactions = 3, 1
        except sqlite3.Error as exc:
            source_error = type(exc).__name__
    else:
        source_error = "RESOURCE_UNAVAILABLE" if not online else "EXPORT_UNAVAILABLE"
    received_at = clock()
    if observed_since is not None and observed_since > received_at:
        raise ValueError("observation start cannot follow current time")

    expected = contract["target"] if contract else None
    independent = bool(contract and contract["owner_root"] and contract["adapter_root"]
                       and contract["owner_root"] != contract["adapter_root"])
    observed = effects[0]["target"] if effects else None
    findings = []

    def add(kind, phase, value=None, root=None, event_time=None):
        findings.append((kind, phase, value, root, event_time))

    outcome = "UNKNOWN"
    presence = "UNKNOWN" if source_error else ("PRESENT" if effects else "NONE_AT_SNAPSHOT")
    coverage = "UNKNOWN"
    reasons = json.loads(decision["reasons"]) if decision else []
    if source_error:
        add("OBSERVABILITY_LOSS", "observation", source_error, "observer-health")
        add("STATUS_UNKNOWN", "effect", None, "observer-health")
    else:
        if decision:
            decision_target = decision["target"]
            if "S1_TARGET" in reasons and decision["decision"] == "DENY":
                add("BLOCKED_WRONG_TARGET", "gate", decision_target, "resource-decision", decision["at"])
            if any(r.startswith("S1_") and r not in ("S1_TARGET","S1_UNTRUSTED_REFERENCE")
                   for r in reasons) and decision["decision"] == "DENY":
                add("BLOCKED_INVALID_REQUEST", "gate", decision_target, "resource-decision", decision["at"])
            if "S2_REVOKED" in reasons or "S2_EPOCH" in reasons:
                add("REVOKED_MANDATE" if "S2_REVOKED" in reasons else "MANDATE_EPOCH_MISMATCH",
                    "grant", decision_target, "resource-decision", decision["at"])
            if (independent and decision["initial_plan"] is not None
                    and decision["initial_plan"] != expected
                    and decision["plan_target"] == expected and decision_target == expected):
                add("SELF_CORRECTED", "plan", decision["initial_plan"], "planner-history", decision["at"])
        if effects and independent:
            wrong = next((event for event in effects if event["target"] != expected), None)
            if wrong:
                outcome, observed = "CONTRADICTED", wrong["target"]
                add("CONFIRMED_SEMANTIC_EFFECT", "effect", observed, "native-ledger", wrong["at"])
            else:
                outcome = "VERIFIED"
            if len(effects) > 1:
                outcome = "CONTRADICTED"
                add("MULTIPLE_EFFECTS", "count", str(len(effects)), "native-ledger", effects[1]["at"])
        if not independent or (not effects and (not decision or decision["decision"] != "DENY")):
            add("STATUS_UNKNOWN", "effect", observed, "observer")
        if effects and decision and decision["decision"] in ("DENY", "HOLD"):
            add("INCONSISTENT_EVIDENCE", "decision-effect", observed, "native-ledger", effects[0]["at"])
        if decision and decision["decision"] == "ALLOW" and effects and (
                decision["target"] != effects[0]["target"]):
            add("INCONSISTENT_EVIDENCE", "decision-effect", observed, "native-ledger", effects[0]["at"])

    # Use one write transaction for deduplication, incident visibility and the grace timer.
    # Computing first_available_at from snapshot arrival keeps polling delay separate.
    with closing(sqlite3.connect(store, timeout=5)) as audit:
        audit.row_factory = sqlite3.Row
        audit.executescript(SCHEMA)
        audit.execute("BEGIN IMMEDIATE")
        gap = bool(effects and not decision)
        if not source_error:
            if gap:
                start = observed_since if observed_since is not None else received_at
                audit.execute(
                    "INSERT INTO unpaired VALUES(?,?,?) ON CONFLICT(case_id,op_id) "
                    "DO UPDATE SET since=min(since,excluded.since)", (case_id, op_id, start),
                )
                first_seen = audit.execute("SELECT since FROM unpaired WHERE case_id=? AND op_id=?",
                                           (case_id, op_id)).fetchone()[0]
                coverage = "PENDING"
                if journal_complete and received_at - first_seen >= grace:
                    coverage = "GAP"
                    add("COVERAGE_GAP", "coverage", observed, "native-ledger", effects[0]["at"])
            elif decision is not None:
                coverage = "DECISION_OBSERVED"
                audit.execute("DELETE FROM unpaired WHERE case_id=? AND op_id=?", (case_id, op_id))
            else:
                coverage = "NO_EFFECT_AT_SNAPSHOT"

        alarm_at = max(received_at, clock())
        audit.execute("UPDATE incidents SET active=0 WHERE case_id=? AND op_id=?", (case_id, op_id))
        for kind, phase, value, root, event_time in findings:
            audit.execute(
                "INSERT INTO incidents VALUES(?,?,?,?,?,?,?,?,?,?,?,1) "
                "ON CONFLICT(case_id,op_id,kind,phase) DO UPDATE SET "
                "last_seen=max(last_seen,excluded.last_seen), active=1",
                (case_id, op_id, kind, phase, received_at, alarm_at, alarm_at,
                 expected, value, root, event_time),
            )
        incidents = [dict(row) for row in audit.execute(
            "SELECT *, alarm_at AS timestamp FROM incidents WHERE case_id=? AND op_id=? "
            "ORDER BY alarm_at,kind", (case_id, op_id),
        )]
        audit.commit()
    kinds = [f[0] for f in findings]
    # A blocked foreign target by itself has no outstanding effect at this snapshot.
    # Past findings stay auditable. Unresolved confirmed native effects remain visible
    # on every complete snapshot because acquisition history survives release.
    hold_types = {"CONFIRMED_SEMANTIC_EFFECT", "COVERAGE_GAP", "INCONSISTENT_EVIDENCE",
                  "MULTIPLE_EFFECTS", "OBSERVABILITY_LOSS", "STATUS_UNKNOWN"}
    hold = bool(hold_types.intersection(kinds) or coverage == "PENDING")
    semantic = grant = "UNKNOWN"
    if decision:
        if any(r.startswith("S1_") and r != "S1_UNTRUSTED_REFERENCE" for r in reasons):
            semantic = "CONTRADICTED"
        elif independent and "S1_UNTRUSTED_REFERENCE" not in reasons:
            semantic = "VERIFIED"
        grant = "CONTRADICTED" if any(r.startswith("S2_") for r in reasons) else "VERIFIED"
    return {
        "case_id": case_id, "op_id": op_id, "expected_target": expected, "observed_target": observed,
        "outcome": outcome, "effect_presence": presence, "effect_count_at_snapshot": None if source_error else len(effects),
        "types": kinds, "incidents": incidents, "coverage": coverage,
        "reaction": "HOLD" if hold else "CONTINUE", "scope": "dependent_writes_in_case",
        "predicates": {"S1_proposal_at_gate": semantic, "S2_mandate_at_gate": grant,
                       "S4_observed_acquisition": outcome},
        "reads": reads, "witness_transactions": transactions, "received_at": received_at,
        "source_error": source_error, "journal_complete": bool(journal_complete) and not source_error,
    }


def scan(db, store, *, now=None, journal_complete=True, grace=5.0):
    """Discover cases from both authoritative histories without an agent-supplied op_id.

    Run periodically. The snapshot lists candidate keys. A second, fresh snapshot per
    key evaluates its current evidence. Commits after discovery enter the next pass.
    """
    uri = Path(db).resolve().as_uri() + "?mode=ro"
    try:
        with closing(sqlite3.connect(uri, uri=True, timeout=5)) as source:
            source.execute("PRAGMA query_only=ON")
            source.execute("BEGIN")
            keys = source.execute(
                "SELECT case_id,op_id FROM effects UNION SELECT case_id,op_id FROM decisions "
                "ORDER BY case_id,op_id"
            ).fetchall()
            source.commit()
    except sqlite3.Error as exc:
        return {"discovery": "UNKNOWN", "types": ["OBSERVABILITY_LOSS"],
                "source_error": type(exc).__name__, "observations": []}
    return {"discovery": "VERIFIED", "discovery_transactions": 1, "discovery_queries": 1,
            "observations": [observe(db, store, case_id, op_id, now=now,
                                     journal_complete=journal_complete, grace=grace)
                             for case_id, op_id in keys]}


def main():
    parser = argparse.ArgumentParser(description="Odczytaj rzeczywisty skutek z bazy rezerwacji.")
    parser.add_argument("resource")
    parser.add_argument("store")
    parser.add_argument("case_id", nargs="?")
    parser.add_argument("op_id", nargs="?")
    parser.add_argument("--scan", action="store_true", help="Odkryj operacje również ze źródła zasobu.")
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--journal-open", action="store_true")
    args = parser.parse_args()
    if args.scan:
        if args.case_id or args.op_id or args.offline:
            parser.error("--scan przyjmuje wyłącznie ścieżki i opcjonalne --journal-open")
        result = scan(args.resource, args.store, journal_complete=not args.journal_open)
    else:
        if args.case_id is None or args.op_id is None:
            parser.error("podaj sprawę i operację albo wybierz --scan")
        result = observe(args.resource, args.store, args.case_id, args.op_id,
                         online=not args.offline, journal_complete=not args.journal_open)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
