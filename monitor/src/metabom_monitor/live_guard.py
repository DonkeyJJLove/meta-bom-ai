"""Read-only target check immediately before a dependent grasp operation.

The resource adapter owns the owner-state reader, ingress bindings and monotonic
clock. Call this for the current attempt inside the resource's control boundary.
An Assessment is diagnostic and cannot be used as a reusable actuator token.
"""
from dataclasses import replace

from . import contract, robot


def _hold(base, reason):
    return replace(base, decision="HOLD", reason=reason)


def assess_grasp(mandate, events, *, now_ms, owner_read_ms, approach_id, clock_id,
                 camera_source, witness_source):
    """Assess the causal history delivered for one operation, including prior approaches.

    Supply a fresh mandate snapshot and its acquisition time from the owner. Events
    come from authenticated, adapter-bound ingress. Source names and roots are
    site configuration. A new operation/version needs its own acquisition cycle.
    The caller retains observations from the operation start for alarm latching.
    """
    if mandate is None:
        return contract.Assessment("HOLD", "owner_snapshot_missing", "UNKNOWN", False, ())
    events = tuple(events)
    try:
        base = contract.assess(mandate, events, now_ms=now_ms, phase="approach",
                               approach_id=approach_id, clock_id=clock_id)
    except ValueError:
        return contract.Assessment("HOLD", "invalid_clock_or_conflicting_evidence",
                                   "UNKNOWN", False, ())
    if base.decision == "DENY":
        return base
    if clock_id != mandate.clock_id:
        return _hold(base, "unknown_clock_relation")
    if (type(owner_read_ms) is not int or not mandate.issued_ms <= owner_read_ms <= now_ms
            or now_ms - owner_read_ms > mandate.freshness_ms):
        return _hold(base, "owner_snapshot_stale_or_unavailable")
    bindings = mandate.sources
    camera = bindings.get(camera_source)
    witness = bindings.get(witness_source)
    producer_roots = {r for source in bindings.values() if "proposal" in source.kinds
                      for r in source.roots}
    if (not camera or not witness or camera_source == witness_source
            or "observation" not in camera.kinds or "observation" not in witness.kinds
            or not camera.roots or not witness.roots or not producer_roots
            or not set(camera.roots).isdisjoint(witness.roots)
            or not producer_roots.isdisjoint((*camera.roots, *witness.roots))):
        return _hold(base, "independent_target_bindings_required")

    scoped = [e for e in events
              if (e.case_id, e.operation_id, e.phase, e.mandate_version, e.clock_id) ==
              (mandate.case_id, mandate.operation_id, "approach", mandate.version, clock_id)
              and e.kind == "observation" and e.source_id in (camera_source, witness_source)
              and mandate.issued_ms <= e.observed_ms <= e.received_ms <= now_ms]
    # A valid warning about another object belongs to the entire operation. Later
    # agreement or renaming the approach cannot resume it with the same mandate.
    warnings = [e.event_id for e in scoped
                if e.value == "observed" and e.resource_id != mandate.resource_id
                and set(e.roots) == set(bindings[e.source_id].roots)]
    if warnings:
        # The base trace covers the current approach. Include the observation
        # that triggered the latch even when it came from an earlier approach.
        historic_ids = sorted(set(warnings).difference(base.evidence_ids))
        evidence_ids = (*base.evidence_ids, *historic_ids)
        return replace(base, decision="HOLD", reason="wrong_target_latched",
                       evidence_ids=evidence_ids)
    if base.decision != "ALLOW":
        return base
    for source_id in (camera_source, witness_source):
        candidates = [e for e in scoped if e.source_id == source_id
                      and e.approach_id == approach_id
                      and now_ms - e.observed_ms <= mandate.freshness_ms]
        if not candidates:
            return _hold(base, "missing_current_target_channel")
        newest = max(e.observed_ms for e in candidates)
        if any(e.value != "observed" or e.resource_id != mandate.resource_id
               or set(e.roots) != set(bindings[source_id].roots)
               for e in candidates if e.observed_ms == newest):
            return _hold(base, "target_channel_unknown_or_conflicting")
    return replace(base, reason="two_current_independent_target_observations")


def replay_gate(episode, frame):
    """Evaluate an archived scene at one frame with only the evidence it contains."""
    from itertools import takewhile
    from .explain import at_frame

    previous = at_frame(episode, frame)
    case = previous["case"]
    op = previous["operation"]
    camera = f"spa-bench:{robot.REVISION}:middle:{episode}"
    witness = f"{op}/independent_target_reader"
    owner = f"{op}/recorded_instruction"
    policy = contract.Mandate(case, op, previous["expected_resource"], "v1", 0, None, 300,
                              previous["clock"],
                              {owner: contract.Source((f"{case}/task_metadata",), ("proposal",)),
                               camera: contract.Source((camera, f"{camera}/initial_scene_labels"), ("observation",)),
                               witness: contract.Source((witness,), ("observation",))},
                              allowed_phases=("approach",), proposal_persists_for_approach=True)
    now = round(frame * 1000 / robot.FPS)
    received = list(takewhile(lambda e: e.received_ms <= now, robot.contract_events(episode)))
    outcome = assess_grasp(policy, received, now_ms=now, owner_read_ms=now,
                           clock_id=policy.clock_id, approach_id=previous["approach_id"],
                           camera_source=camera, witness_source=witness)
    return {"case": case, "frame": frame, "clock": policy.clock_id,
            "mode": "offline_replay", "owner_snapshot": "fixed_recorded_instruction",
            "original_action": previous["action"], "commit_assessment": outcome.to_dict(),
            "independent_target_reader_present": False, "physical_actuation": False}


def configure(parser):
    parser.add_argument("episode", type=int, choices=robot.episode_ids())
    parser.add_argument("--frame", type=int, required=True)
