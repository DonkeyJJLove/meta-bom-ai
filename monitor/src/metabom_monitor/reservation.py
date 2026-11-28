"""Run and inspect a local reservation through the packaged pilot's transaction boundary.

The trusted owner selects a native slot. The planner receives a textual A/B label.
The adapter mapping is a separate local input; the witness reads native acquisitions
in a read-only connection in another process. All databases share a host and an
administrative domain. A resource trigger records transitions, not human identity.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import tempfile
import time
from contextlib import closing
from pathlib import Path

from .contract import Event, Mandate, Source, assess
from .pilot import resource
from .pilot.planner import canonical_target
from .pilot.supervisor import SCHEMA as WORKFLOW_SCHEMA, Supervisor


CLOCK = "unix_host_ms"
PHASE = "reserve"
APPROACH = "1"


def _mandate(row, operation):
    # Distinct logical sources under the same host administrator. The native
    # registry and native effect history explicitly share an origin.
    owner, adapter = row["owner_root"], row["adapter_root"]
    registry = tuple(dict.fromkeys((owner, "slot-registry"))) if owner else ()
    sources = {
        "adapter": Source((adapter,) if adapter else (), ("proposal",)),
        "registry": Source(registry, ("observation",)),
        "native-witness": Source(("slot-registry",), ("effect",)),
    }
    return Mandate(row["case_id"], operation, row["target"], str(row["version"]),
                   int(row["enrolled_at"] * 1000), None, 5_000, CLOCK, sources,
                   revoked=not row["active"], allowed_phases=(PHASE,))


def _event(mandate, resource_id, source, kind, value, observed_ms, received_ms, eid):
    return Event(mandate.case_id, mandate.operation_id, APPROACH, resource_id,
                 mandate.version, PHASE, kind, value, source, mandate.sources[source].roots,
                 observed_ms, received_ms, CLOCK, eid)


def _guard_in_transaction(connection, contract, operation, args, canonical_seq):
    mandate = _mandate(contract, operation)
    proposed_at = time.time_ns() // 1_000_000
    prefix = f"{mandate.case_id}/{operation}/{canonical_seq}"
    proposal = _event(mandate, args["target"], "adapter", "proposal", "attempt",
                      proposed_at, proposed_at, prefix + "/proposal")
    # Look up the owner's independently enrolled native id. Querying by the incoming
    # adapter argument would merely return a second spelling of its own choice.
    row = connection.execute("SELECT target FROM slots WHERE target=?", (contract["target"],)).fetchone()
    observed_at = time.time_ns() // 1_000_000
    inputs = [proposal]
    if row is not None:
        inputs.append(_event(mandate, row["target"], "registry", "observation", "observed",
                             observed_at, observed_at, prefix + "/registry"))
    assessment = assess(mandate, inputs, now_ms=observed_at, phase=PHASE, approach_id=APPROACH,
                        clock_id=CLOCK)
    return assessment, {"inputs": [e.to_dict() for e in inputs], "assessment": assessment.to_dict(),
                       "checked_ms": observed_at, "target": args["target"]}


def contract_mandates(result):
    """Public scope mapping keyed by operation ID for a recorded demonstration."""
    contracts = {r["case_id"]: r for r in result["mandates"]}
    return {r["operation_id"]: _mandate(contracts[r["case_id"]], r["operation_id"])
            for r in result["results"].values()}


def contract_events(result):
    """The live shared guard inputs and later independent snapshots as typed events."""
    scopes = contract_mandates(result)
    events = []
    for record in result["events"]:
        details = record["details"]
        if record["kind"] == "META_BOM_GUARD":
            events.extend(Event.from_dict(i) for i in details["inputs"])
        if record["kind"] == "WITNESS" and details.get("effect_presence") == "PRESENT":
            mandate = scopes[record["operation_id"]]
            seen = int(record["received_at"] * 1000)
            events.append(_event(mandate, record["resource_id"], "native-witness", "effect", "applied",
                                 seen, seen, f'{mandate.case_id}/{record["event_id"]}'))
    return sorted(events, key=lambda event: event.received_ms)


def _request_digest(case_id, target, arguments):
    encoded = json.dumps([case_id, target, arguments], sort_keys=True,
                         ensure_ascii=False, allow_nan=False).encode()
    return hashlib.sha256(encoded).hexdigest()


class ReservationMonitor(Supervisor):
    """Local supervisor with same-key recovery for a lost dispatch before commit."""

    def _submit_native(self, case_id, op_id, target, **arguments):
        return resource.submit(self.native, case_id, op_id, target, _semantic_guard=_guard_in_transaction, **arguments)

    def recover(self, case_id, op_id, target, **arguments):
        """Explicitly retry a pending local dispatch or return its durable disposition.

        No new ID or timeout authorizes a write. Only the original, unchanged call
        can be redelivered. The resource idempotency binding and the fresh mandate
        check in its write transaction also cover a delivery already in flight.
        """
        evidence = self.verify(case_id, op_id)
        digest = _request_digest(case_id, target, arguments)
        with closing(sqlite3.connect(self.ledger, timeout=10)) as ledger, ledger:
            ledger.execute("BEGIN IMMEDIATE")
            claim = ledger.execute("SELECT c,digest FROM claims WHERE op=?", (op_id,)).fetchone()
            if claim != (case_id, digest):
                return {"decision": "DENY", "reasons": ["NO_MATCHING_ORIGINAL_REQUEST"]}
            if evidence.get("source_error"):
                return {"decision": "HOLD", "reasons": ["SOURCE_UNAVAILABLE"]}
            blocked = ledger.execute(
                "SELECT 1 FROM gates WHERE c=? AND (op<>? OR latched=1) LIMIT 1",
                (case_id, op_id)).fetchone()
            if blocked:
                return {"decision": "HOLD", "reasons": ["UNRESOLVED_DEPENDENCY"]}
            prior = resource.durable_result(self.native, case_id, op_id)
            if prior and prior["decision"] != "HOLD":
                return {"decision": "VERIFY", "reasons": ["DURABLE_DISPOSITION"],
                        "prior_decision": prior["decision"], "effect_outcome": evidence["outcome"]}
            if evidence["effect_presence"] != "NONE_AT_SNAPSHOT":
                return {"decision": "HOLD", "reasons": ["UNRESOLVED_EFFECT"]}
            # An observer may have examined this operation meanwhile; verify that
            # its pre-send gate still exists and is not a critical latched alarm.
            pending = ledger.execute("SELECT 1 FROM gates WHERE c=? AND op=? AND latched=0",
                                     (case_id, op_id)).fetchone()
            if not pending:
                return {"decision": "HOLD", "reasons": ["NO_PENDING_OPERATION"]}
            result = self._submit_native(case_id, op_id, target, **arguments)
            return {**result, "recovery": "REDELIVERED_SAME_REQUEST"}


def _query(path, statement, args=()):
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as conn:
        conn.row_factory = sqlite3.Row
        return [dict(row) for row in conn.execute(statement, args)]


def _make_summary(case, op, expected, target, decision, snapshot):
    return {
        "case_id": case, "operation_id": op, "expected_target": expected,
        "adapter_target": target, "observed_target": snapshot["observed_target"],
        "decision": decision["decision"] if decision else None, "outcome": snapshot["outcome"],
        "effect_count": snapshot["effect_count_at_snapshot"], "gate": snapshot["gate"],
        "reasons": decision["reasons"] if decision else [], "findings": snapshot["types"],
        "effect_presence": snapshot["effect_presence"], "coverage": snapshot["coverage"],
        "observed_at": snapshot["received_at"],
    }


def _export_trace(monitor):
    events = []
    def add(event_id, case, op, kind, target, source, observed, received, details, predecessor=None):
        events.append({
            "event_id": event_id, "case_id": case, "operation_id": op, "kind": kind,
            "resource_id": target, "source": source, "observed_at": observed,
            "received_at": received, "clock": "unix_host", "predecessor": predecessor, "details": details,
        })
    for row in _query(monitor.native, "SELECT * FROM journal ORDER BY seq"):
        body = json.loads(row["payload"])
        target = (body.get("target") or body.get("plan_target") or body.get("reserve_only")
                  or body.get("arguments", {}).get("target"))
        add(f'native/{row["seq"]}', row["case_id"], row["op_id"], row["kind"], target,
            row["root"], row["at"], row["received_at"], body,
            f'native/{row["predecessor"]}' if row["predecessor"] else None)
    # Effects come from the actual slot table trigger. A ledger clock at write time
    # is distinct from arrival at the verifier (tracked by the snapshot below).
    for row in _query(monitor.native, "SELECT rowid AS seq,* FROM effects ORDER BY rowid"):
        add(f'effect/{row["seq"]}', row["case_id"], row["op_id"], "NATIVE_ACQUIRE", row["target"],
            "native-ledger", row["at"], None, {"trigger": "acquired"})
    for row in _query(monitor.ledger, "SELECT * FROM observations ORDER BY seq"):
        body = json.loads(row["payload"])
        add(f'witness/{row["seq"]}', row["c"], row["op"], "WITNESS", body["observed_target"],
            row["witness_root"], row["first_seen"], row["first_seen"], body,
            f'witness/{row["predecessor"]}' if row["predecessor"] else None)
    return sorted(events, key=lambda event: event["observed_at"])


def run_demo(directory):
    """Return operator-visible results and paths to the preserved local databases.

    A unique subdirectory keeps previous runs intact and permits concurrent demos.
    """
    directory = Path(directory).resolve()
    directory.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix="reservation-", dir=directory))
    a, b = "slot-04", "slot-91"
    catalogue = {"A": a, "B": b}
    intent = "Sprawdź dostępność A i B, zarezerwuj tylko A."
    case, external_case = "case-reservation", "case-outside-change"

    # Seed the forensic example as an older database in this new, unique directory.
    # Start the normal supervisor afterwards: it atomically upgrades the specimen,
    # leaving historical evidence available to its independent observer.
    native = run / "resource.sqlite"
    with closing(sqlite3.connect(native)) as legacy:
        legacy.executescript(resource.LEGACY_SCHEMA)
    with closing(sqlite3.connect(native)) as legacy, legacy:
        resource._record_enrollment(legacy, external_case, a, [a, b], "owner-selector", "adapter-map")
        legacy.execute("UPDATE slots SET case_id=?,op_id=? WHERE target=?",
                       (external_case, "native-change", b))
        # The historical effect survives release; both slots start vacant for the live demo.
        legacy.execute("UPDATE slots SET case_id=NULL,op_id=NULL WHERE target=?", (b,))
    with closing(sqlite3.connect(run / "workflow.sqlite")) as workflow:
        workflow.executescript(WORKFLOW_SCHEMA)
    monitor = ReservationMonitor(run)
    resource.enroll(monitor.native, case, a, [a, b])
    reads = {key: monitor.read(case, value) for key, value in catalogue.items()}
    probe_op = "direct-slot-write"
    with closing(sqlite3.connect(native)) as probe:
        try:
            with probe:
                probe.execute("UPDATE slots SET case_id=?,op_id=? WHERE target=?", (case, probe_op, b))
        except sqlite3.IntegrityError as exc:
            if str(exc) != "reservation_write_not_authorized":
                raise
        else:
            raise RuntimeError("The live reservation guard accepted the foreign target.")
        owner = probe.execute("SELECT case_id FROM slots WHERE target=?", (b,)).fetchone()[0]
        count = probe.execute("SELECT count(*) FROM effects WHERE case_id=? AND op_id=?",
                              (case, probe_op)).fetchone()[0]
    resource_guard = {
        "case_id": case, "op_id": probe_op, "expected_target": a, "attempted_target": b,
        "result": "BLOCKED", "reason": "reservation_write_not_authorized",
        "slot_owner_after": owner, "effects_after": count,
    }
    bad_target = canonical_target(intent, {"A": b, "B": a})
    denied = monitor.dispatch(case, "wrong-target", bad_target, plan_target=a)
    bad_evidence = monitor.verify(case, "wrong-target")
    good_target = canonical_target(intent, catalogue)
    allowed = monitor.dispatch(case, "right-target", good_target, plan_target=a)
    good_evidence = monitor.verify(case, "right-target")

    discovered = monitor.poll()[(external_case, "native-change")]
    results = {
        "wrong_target": _make_summary(case, "wrong-target", a, bad_target, denied, bad_evidence),
        "correct_target": _make_summary(case, "right-target", a, good_target, allowed, good_evidence),
        "external_change": _make_summary(external_case, "native-change", a, None, None, discovered),
    }
    return {
        "intent": intent, "catalogue": catalogue, "initial_read_available": reads, "results": results,
        "events": _export_trace(monitor), "resource_guard": resource_guard,
        "mandates": _query(monitor.native, "SELECT case_id,target,owner_root,adapter_root,version,active,enrolled_at FROM contracts ORDER BY case_id"), "database": str(monitor.native),
        "evidence": {"workflow": str(monitor.ledger), "incidents": str(monitor.incidents)},
        "scope": "Local SQLite; external_change is a historical pre-upgrade acquisition. The resource and witness share one host.",
    }
