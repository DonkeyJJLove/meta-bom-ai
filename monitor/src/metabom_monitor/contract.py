"""Scoped decisions on operator-bound evidence and immutable JSONL snapshots.

The adapter authenticates the producer at ingress and selects *source_id* there.
A Source is an operator policy entry. Correlation is declared conservatively:
two copies or two channels with a shared upstream root cannot confirm one another.
Local hash chains detect corruption relative to a separately retained head.
"""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
from collections.abc import Iterable, Mapping
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

VOCAB = {
    "proposal": {"attempt"}, "observation": {"observed", "unknown", "lost"},
    "effect": {"applied"}, "ack": {"received"}, "stop_request": {"requested"},
    "stop_ack": {"received"}, "stopped": {"stationary"},
}


@dataclass(frozen=True)
class Source:
    """Ingress binding, fault-domain/upstream roots, and permitted assertions."""
    roots: tuple[str, ...]
    kinds: tuple[str, ...]


@dataclass(frozen=True)
class Mandate:
    """Current authority snapshot supplied by the trusted owner-side adapter.

    Times are integer milliseconds in clock_id. Expiration is exclusive.
    Freshness applies to evidence needed to act, not to historical effects.
    """
    case_id: str
    operation_id: str
    resource_id: str
    version: str
    issued_ms: int
    expires_ms: int | None
    freshness_ms: int
    clock_id: str
    sources: Mapping[str, Source]
    revoked: bool = False
    allowed_phases: tuple[str, ...] = ()
    proposal_persists_for_approach: bool = False


@dataclass(frozen=True)
class Event:
    case_id: str
    operation_id: str
    approach_id: str
    resource_id: str
    mandate_version: str
    phase: str
    kind: str
    value: str
    source_id: str
    roots: tuple[str, ...]
    observed_ms: int
    received_ms: int
    clock_id: str
    event_id: str

    def __post_init__(self) -> None:
        for name in ("case_id", "operation_id", "approach_id", "resource_id",
                     "mandate_version", "phase", "source_id", "clock_id", "event_id"):
            if not isinstance(getattr(self, name), str) or not getattr(self, name):
                raise ValueError(f"missing or invalid {name}")
        if self.kind not in VOCAB or self.value not in VOCAB[self.kind]:
            raise ValueError(f"unsupported event {self.kind}/{self.value}")
        if isinstance(self.roots, str) or not isinstance(self.roots, (list, tuple)):
            raise ValueError("roots must be a sequence of named domains")
        if any(not isinstance(r, str) or not r for r in self.roots):
            raise ValueError("invalid provenance root")
        object.__setattr__(self, "roots", tuple(self.roots))
        if type(self.observed_ms) is not int or type(self.received_ms) is not int:
            raise ValueError("event times must be integer milliseconds")
        if self.observed_ms < 0 or self.received_ms < self.observed_ms:
            raise ValueError("impossible evidence timestamps on shared clock")

    def to_dict(self) -> dict[str, Any]:
        out = asdict(self)
        out["roots"] = list(self.roots)
        return out

    @classmethod
    def from_dict(cls, obj: Mapping[str, Any]) -> Event:
        return cls(**dict(obj))


def bind_ingress(source_id: str, mandate: Mandate, payload: Mapping[str, Any],
                 *, received_ms: int, clock_id: str) -> Event:
    """Build an event from an already authenticated adapter or owned process.

    The caller supplies transport identity, arrival time and clock out of band.
    Wire payloads cannot assign these fields or override fault-domain policy.
    Any data-dependent ancestry must be understood by this stationary binding:
    use a separate configured ingress for a derived or degraded stream.
    """
    forbidden = {"source_id", "roots", "received_ms", "clock_id"}
    if forbidden.intersection(payload):
        raise ValueError("payload tried to override ingress metadata")
    source = mandate.sources.get(source_id)
    if source is None or payload.get("kind") not in source.kinds:
        raise ValueError("source not registered for this assertion")
    return Event.from_dict({**payload, "source_id": source_id, "roots": source.roots,
                            "received_ms": received_ms, "clock_id": clock_id})


@dataclass(frozen=True)
class Assessment:
    decision: str
    reason: str
    effect: str
    stopped: bool
    evidence_ids: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _unique(events: Iterable[Event]) -> list[Event]:
    index: dict[str, Event] = {}
    for event in events:
        previous = index.setdefault(event.event_id, event)
        if previous != event:
            raise ValueError(f"conflicting event_id {event.event_id}")
    return list(index.values())


def _bound(event: Event, mandate: Mandate) -> bool:
    source = mandate.sources.get(event.source_id)
    return bool(source and source.roots and event.kind in source.kinds
                and set(source.roots) == set(event.roots))


def _latest_by_source(events: list[Event]) -> list[Event]:
    latest = {}
    for event in events:
        latest[event.source_id] = max(event.observed_ms,
                                      latest.get(event.source_id, -1))
    return [e for e in events if e.observed_ms == latest[e.source_id]]


def assess(mandate: Mandate, events: Iterable[Event], *, now_ms: int,
           phase: str, approach_id: str, clock_id: str,
           require_observation: bool = True) -> Assessment:
    """Evaluate one operation/approach/phase on the common clock up to now.

    A wrong proposal is denied. A disagreement of projection and proposal holds
    a dependent operation. A bound independent effect is retrospective. This
    pure assessment never dispatches a command, spends a quota or restarts motion.
    """
    if type(now_ms) is not int or mandate.freshness_ms < 0:
        raise ValueError("invalid evaluation time or freshness budget")
    if clock_id != mandate.clock_id:
        return Assessment("HOLD", "unknown_clock_relation", "UNKNOWN", False, ())
    if mandate.allowed_phases and phase not in mandate.allowed_phases:
        return Assessment("DENY", "phase_outside_mandate", "UNKNOWN", False, ())
    # A camera prediction belongs to a specific approach. A verified commit,
    # established contradiction or pending stop remains latched for the whole
    # operation; starting another approach cannot clear it.
    operation_events = [e for e in events
                        if (e.case_id, e.operation_id, e.phase, e.mandate_version, e.clock_id)
                        == (mandate.case_id, mandate.operation_id, phase, mandate.version, clock_id)
                        and e.received_ms <= now_ms and e.observed_ms >= mandate.issued_ms]
    applicable = [e for e in operation_events if e.approach_id == approach_id
                  or e.kind in {"effect", "stop_request", "stopped"}]
    trusted = _unique(e for e in applicable if _bound(e, mandate))
    producer_roots = {r for s in mandate.sources.values() if "proposal" in s.kinds
                      for r in s.roots}

    def independent(event: Event) -> bool:
        return bool(producer_roots) and producer_roots.isdisjoint(event.roots)

    effects = [e for e in trusted if e.kind == "effect" and independent(e)]
    if any(e.resource_id != mandate.resource_id for e in effects):
        effect = "CONTRADICTED"
    elif effects:
        effect = "VERIFIED"
    else:
        effect = "UNKNOWN"

    # A stop acknowledgement is transport evidence only. The observer of
    # stationary arm AND jaws must have its own roots and see them after request.
    stops = [e for e in trusted if e.kind == "stop_request"]
    stationary = [e for e in trusted if e.kind == "stopped"]
    last_stop = max((e.observed_ms for e in stops), default=None)
    latest_stops = [e for e in stops if e.observed_ms == last_stop]
    stopped = bool(latest_stops) and all(
        any(s.resource_id == request.resource_id and s.approach_id == request.approach_id
            and s.observed_ms > request.observed_ms
            and independent(s) and set(s.roots).isdisjoint(request.roots)
            for s in stationary) for request in latest_stops
    )

    def result(decision: str, reason: str) -> Assessment:
        return Assessment(decision, reason, effect, stopped,
                          tuple(e.event_id for e in trusted))

    expired = mandate.expires_ms is not None and now_ms >= mandate.expires_ms
    if mandate.revoked or now_ms < mandate.issued_ms or expired:
        return result("DENY", "mandate_inactive")
    if effect == "CONTRADICTED":
        return result("HOLD", "contradicted_effect")
    if effect == "VERIFIED":
        return result("HOLD", "effect_already_verified")
    if stops:
        return result("HOLD", "stop_requested")
    fresh = [e for e in trusted if now_ms - e.observed_ms <= mandate.freshness_ms]
    # Recorded immutable mission instructions can outlive a sensor frame. An
    # adapter opts in only for the current approach under this mandate version.
    proposal_inputs = trusted if mandate.proposal_persists_for_approach else fresh
    proposals = _latest_by_source([e for e in proposal_inputs if e.kind == "proposal"])
    if not proposals:
        return result("HOLD", "missing_current_proposal")
    if any(e.resource_id != mandate.resource_id for e in proposals):
        return result("DENY", "target_outside_mandate")
    if not require_observation:
        return result("ALLOW", "mandate_and_proposal_match")
    # A known camera may report changed ancestry after an earlier valid frame.
    # Its previous frame must not mask loss of independence at that ingress.
    incoming = [e for e in applicable if e.kind == "observation"
                and e.source_id in mandate.sources
                and "observation" in mandate.sources[e.source_id].kinds
                and now_ms - e.observed_ms <= mandate.freshness_ms]
    latest = _latest_by_source(incoming)
    unsuitable = {e.source_id for e in latest if not _bound(e, mandate) or not independent(e)}
    current = [e for e in latest if e.source_id not in unsuitable]
    if not current:
        return result("HOLD", "missing_fresh_independent_observation")
    if any(e.value != "observed" or e.resource_id != mandate.resource_id for e in current):
        return result("HOLD", "observation_unknown_or_conflicting")
    return result("ALLOW", "target_independently_observed")


def _digest(previous: str, event: Event) -> str:
    data = json.dumps({"previous": previous, "event": event.to_dict()},
                      sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(data.encode()).hexdigest()


EMPTY_HEAD = "0" * 64


def write_ledger(path: str | Path, events: Iterable[Event | Mapping[str, Any]]) -> str:
    """Publish a complete snapshot once, atomically, without overwriting path."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    head = EMPTY_HEAD
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", newline="\n",
                                     dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            unique = _unique(e if isinstance(e, Event) else Event.from_dict(e) for e in events)
            for event in unique:
                digest = _digest(head, event)
                row = {"previous": head, "event": event.to_dict(), "digest": digest}
                stream.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
                head = digest
            stream.flush()
            os.fsync(stream.fileno())
            stream.close()
            os.link(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)
    return head


def read_ledger(path: str | Path, expected_head: str | None = None) -> list[Event]:
    """Check canonical chain and optional externally retained terminal digest."""
    head = EMPTY_HEAD
    result = []
    with Path(path).open(encoding="utf-8") as stream:
        for idx, line in enumerate(stream, 1):
            row = json.loads(line)
            event = Event.from_dict(row["event"])
            digest = _digest(head, event)
            if row["previous"] != head or row["digest"] != digest:
                raise ValueError(f"ledger integrity mismatch at row {idx}")
            result.append(event)
            head = digest
    if expected_head is not None and head != expected_head:
        raise ValueError("unexpected terminal ledger digest")
    if len(_unique(result)) != len(result):
        raise ValueError("duplicate event record in snapshot")
    return result
