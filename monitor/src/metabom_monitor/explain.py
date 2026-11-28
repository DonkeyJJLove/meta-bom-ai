"""What evidence was available at this frame, before retrospective scoring?"""
from itertools import takewhile

from . import robot
from .contract import Mandate, Source, assess


def at_frame(episode: int, frame: int) -> dict:
    align = robot._one("alignment.csv", episode)
    if not 0 <= frame < int(align["n_frames"]):
        raise ValueError(f"Klatka musi mieścić się w zakresie 0–{int(align['n_frames'])-1}.")
    case = f"SO101/{episode}"
    operation = f"{case}/transfer"
    clock = f"{case}/replay-clock-ms"
    camera = f"spa-bench:{robot.REVISION}:middle:{episode}"
    expected = robot._one("registered.csv", episode)["expected"]
    policy = Mandate(case_id=case, operation_id=operation, resource_id=expected,
                     version="v1", issued_ms=0, expires_ms=None, freshness_ms=300,
                     clock_id=clock, allowed_phases=("approach",), proposal_persists_for_approach=True,
                     sources={
                         f"{operation}/recorded_instruction": Source((f"{case}/task_metadata",), ("proposal",)),
                         camera: Source((camera, f"{camera}/initial_scene_labels"), ("observation",)),
                     })
    ms = round(frame * 1000 / robot.FPS)
    before = list(takewhile(lambda e: e.received_ms <= ms, robot.contract_events(episode)))
    last_sample = None
    for sample in robot.events_for_episode(episode):
        if sample["frame"] > frame:
            break
        last_sample = sample
        if sample["first_warning"]:
            break
    if not before or last_sample is None:
        raise ValueError("Brak danych epizodu.")
    latched = last_sample["first_warning"]
    current_hypothesis = last_sample["approach_hypothesis_id"] or f"{operation}/unassigned"
    # The first warning remains held. We report its original assessment and time.
    policy_time = round(last_sample["frame"] * 1000 / robot.FPS) if latched else ms
    assessment = assess(policy, before, now_ms=policy_time, approach_id=current_hypothesis,
                        phase="approach", clock_id=clock)
    decision = assessment.decision
    reason = assessment.reason
    if latched:
        decision, reason = "HOLD", "first_warning_latched"
    elif last_sample["selected_object"] is None:
        decision, reason = "HOLD", "no_qualified_current_target"
    return {
        "case": case, "operation": operation, "requested_frame": frame,
        "last_sample_used": last_sample["frame"], "expected_resource": expected,
        "observed_resource": last_sample["selected_object"], "approach_id": current_hypothesis,
        "clock": clock, "decision_mode": "passive_replay", "action": decision, "reason": reason,
        "semantic_assessment": assessment.to_dict(), "actuator_present": False,
        "first_warning_latched": latched, "evaluated_at_ms": policy_time,
        "next_observation": ("potwierdź tożsamość obiektu z innego widoku przed kontynuacją"
                             if decision == "HOLD" else None),
    }
