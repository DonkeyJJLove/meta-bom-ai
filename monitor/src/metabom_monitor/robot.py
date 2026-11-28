"""Causal SO-101 warning and a separate, retrospective interval audit.

The operational stream has only the fixed camera's jaw estimates, initial object
registration and the requested target. It cannot command any physical actuator.
"""
from collections import Counter, deque
from functools import lru_cache
from importlib.resources import files
from pathlib import Path
import csv
import gzip
import io
import json
import math

FPS = 30
DATA = files("metabom_monitor.robotdata")
REVISION = "b04f54b130ea84f25ab711b6dece329b3eaa8245"
PROTOCOL = "fixed-camera-geometric-v1"


@lru_cache(maxsize=None)
def _csv(name):
    with DATA.joinpath(name).open("r", encoding="utf-8-sig", newline="") as handle:
        return tuple(csv.DictReader(handle))


@lru_cache(maxsize=None)
def _json(name):
    return json.loads(DATA.joinpath(name).read_text(encoding="utf-8"))


def episode_ids():
    return tuple(int(row["episode"]) for row in _csv("registered.csv"))


def _rows(name, episode):
    return [r for r in _csv(name) if int(r["episode"]) == episode]


def _one(name, episode):
    rows = _rows(name, episode)
    if len(rows) != 1:
        raise ValueError(f"Nieznany epizod lub niejednoznaczny rekord: {episode} ({name})")
    return rows[0]


def _num(value):
    return int(value) if value not in ("", None) else None


def _seconds(frame):
    return round(frame / FPS, 6) if frame is not None else None


def _budget(milliseconds):
    if isinstance(milliseconds, bool) or not isinstance(milliseconds, int) or milliseconds < 0:
        raise ValueError("Budżet musi być nieujemną całkowitą liczbą milisekund.")


class ApproachMonitor:
    """Streaming port of the frozen geometric rule; state persists within one episode."""
    def __init__(self, objects):
        self.objects = [(r["object"], float(r["x"]), float(r["y"])) for r in objects]
        if not self.objects or len({name for name, _, _ in self.objects}) != len(self.objects):
            raise ValueError("Rejestr sceny musi zawierać jedno położenie dla każdego celu.")
        if any(not name or not math.isfinite(x) or not math.isfinite(y)
               for name, x, y in self.objects):
            raise ValueError("Niepoprawna etykieta lub współrzędna rejestru sceny.")
        self.trail = deque(maxlen=4)
        self.origin = None
        self.candidate = None
        self.streak = 0
        self.previous_frame = None

    def step(self, frame, observation):
        if type(frame) is not int or frame < 0:
            raise ValueError("Numer klatki musi być nieujemną liczbą całkowitą.")
        if self.previous_frame is not None:
            if frame <= self.previous_frame:
                raise ValueError("Klatka nie jest późniejsza od ostatniego pomiaru.")
            if frame - self.previous_frame != 3:
                self.trail.clear()
                self.candidate, self.streak = None, 0
        self.previous_frame = frame
        evidence = dict(candidate=None, distance_px=None, margin_px=None, projected_xy=None,
                        streak=0, selected_object=None, jaw_xy=None, orange_pixels=0)
        if observation is None or not all(math.isfinite(v) for v in observation) or observation[2] <= 0:
            self.trail.clear()
            self.candidate, self.streak = None, 0
            return evidence
        x, y, count = observation
        evidence.update(jaw_xy=[x, y], orange_pixels=count)
        if self.origin is None:
            self.origin = (x, y)
        self.trail.append((x, y))
        if len(self.trail) < 4 or math.dist(self.origin, (x, y)) < 24:
            self.candidate, self.streak = None, 0
            return evidence
        x0, y0 = self.trail[0]
        px = x + max(-17, min(17, .17 * ((x - x0) / .3)))
        py = y + max(-17, min(17, .17 * ((y - y0) / .3))) + 9
        distances = sorted((math.hypot(px - ox, py - oy), label)
                           for label, ox, oy in self.objects)
        d, name = distances[0]
        margin = distances[1][0] - d if len(distances) > 1 else 999
        evidence.update(projected_xy=[round(px, 2), round(py, 2)],
                        distance_px=round(d, 2), margin_px=round(margin, 2))
        if count < 100 or d > 32 or margin < 12:
            self.candidate, self.streak = None, 0
            return evidence
        self.streak = self.streak + 1 if name == self.candidate else 1
        self.candidate = name
        evidence.update(candidate=name, streak=self.streak,
                        selected_object=name if self.streak >= 3 else None)
        return evidence


def live_events(episode, observations, objects, expected):
    """Accept an iterator of (frame, x, y, signal_size) samples; never prefetch."""
    monitor = ApproachMonitor(objects)
    if expected not in {name for name, _, _ in monitor.objects}:
        raise ValueError("Zlecony zasób nie ma jednoznacznej rejestracji na starcie sceny.")
    first_warning = None
    op = f"SO101/{episode}/transfer"
    camera = f"spa-bench:{REVISION}:middle:{episode}"
    for frame, x, y, count in observations:
        evidence = monitor.step(frame, (x, y, count) if x != "" and x is not None else None)
        chosen = evidence["selected_object"]
        is_alarm = bool(chosen and chosen != expected and first_warning is None)
        if is_alarm:
            first_warning = frame
        streak = evidence["streak"]
        hypothesis = f"{op}/proposal/{frame - 3 * (streak - 1)}" if streak else None
        yield {
            "event_id": f"{op}/camera/{frame}", "case_id": f"SO101/{episode}",
            "operation_id": op, "episode": episode, "frame": frame,
            "t_s": _seconds(frame), "clock": "fixed_camera_episode_time",
            "arrival_time_s": None, "hardware_decision_time_s": None,
            "source": camera, "input_roots": [camera, f"{camera}/initial_scene_labels"],
            "expected_object": expected, "registered_mandate": f"{op}/instruction/v1",
            "approach_hypothesis_id": hypothesis, "first_warning": is_alarm,
            "passive_hold_latched": first_warning is not None, "decision_mode": "shadow",
            "effect_verdict": "UNKNOWN", "physical_actuation": False, **evidence,
        }


def events_for_episode(episode):
    expected = _one("registered.csv", episode)["expected"]
    limit = int(_one("alignment.csv", episode)["n_frames"])
    observations = (r for r in _json("tips.json")[str(episode)] if r[0] < limit)
    yield from live_events(episode, observations, _rows("points.csv", episode), expected)


@lru_cache(maxsize=1)
def _encoders():
    grouped = {}
    with gzip.open(io.BytesIO(DATA.joinpath("encoder.csv.gz").read_bytes()), "rt") as handle:
        for row in csv.DictReader(handle):
            grouped[(int(row["episode"]), int(row["frame"]))] = {
                "timestamp_s": float(row["timestamp_s"]),
                "measured": float(row["measured_gripper"]),
                "requested": float(row["requested_gripper"]),
            }
    return grouped


def endpoint_object(witness):
    """Read a target-independent terminal object from optical measurements."""
    if witness["assay"] == "can":
        def patch_color(reading):
            red, blue = reading[:2]
            if red >= 120 and red >= 2 * blue:
                return "red"
            if blue >= 120 and blue >= 2 * red:
                return "blue"
            return "?"
        if witness["template_corr"] < .7 or patch_color(witness["initial"]) != "?":
            return "UNKNOWN"
        votes = [patch_color(counts) for counts in witness["counts"]]
        for color, other in (("red", "blue"), ("blue", "red")):
            if votes.count(color) >= 2 and other not in votes:
                return color
        return "UNKNOWN"
    if witness["assay"] != "sharpener":
        raise ValueError("Nieznana reguła pomiaru skutku.")
    base = witness["initial"]
    votes = []
    for sample in witness["counts"]:
        delta = {c: sample[c]["bowl"] - base[c]["bowl"] for c in ("red", "green")}
        valid = [c for c, other in (("red", "green"), ("green", "red"))
                 if base[c]["source"] >= 45 and sample[c]["source"] <= .55 * base[c]["source"]
                 and delta[c] >= 35 and delta[c] >= 1.7 * max(delta[other], 0)]
        votes.append(valid[0] if len(valid) == 1 else "UNKNOWN")
    return next((c for c in ("red", "green") if votes.count(c) >= 3), "UNKNOWN")


def _annotated_reference(episode):
    cohort = _one("cohort.csv", episode)
    contacts = _rows("contacts.csv", episode)
    focus = next(r for r in contacts if r["focus"] == "1")
    adjudication = _rows("approaches.csv", episode)
    if cohort["reference"] == "no_completed_transfer":
        group = "incomplete"
    elif cohort["reference"] == cohort["expected"]:
        group = "correct_endpoint"
    else:
        group = "wrong_choice"
    witness = _json("endpoint_witnesses.json")[str(episode)]
    observed = endpoint_object(witness)
    verdict = "UNKNOWN" if observed == "UNKNOWN" else (
        "VERIFIED" if observed == cohort["expected"] else "CONTRADICTED")
    return {
        "stage": "retrospective_only", "group": group, "focused_object": focus["object"],
        "last_clear_frame": _num(focus["last_clear"]), "first_evidence_frame": _num(focus["first_evidence"]),
        "closure_onset_frame": _num(focus["closure_onset"]), "contacts": contacts,
        "secondary_events": _rows("secondary.csv", episode),
        "relation": adjudication[0]["physical_relationship"] if adjudication else "control",
        "relation_note": adjudication[0]["evidence_from_trajectory"] if adjudication else None,
        "published_first_alarm_frame": _num(adjudication[0]["first_operational_alarm_frame"]) if adjudication else None,
        "published_first_alarm_object": adjudication[0]["predicted_resource"] if adjudication else None,
        "reference_endpoint": cohort["reference"], "terminal_camera_observed": observed,
        "terminal_verdict": verdict, "terminal_source": "fixed_camera_terminal_window",
        "terminal_witness": witness,
    }


def _reaches(frames, budget_ms):
    return frames is not None and (frames > 0 if budget_ms == 0 else frames * 1000 >= budget_ms * FPS)


def replay_episode(episode: int, budget_ms: int = 500):
    _budget(budget_ms)
    align = _one("alignment.csv", episode)
    events = events_for_episode(episode)
    alarm = None
    n = 0
    for event in events:
        n += 1
        if event["first_warning"]:
            alarm = event
    ref = _annotated_reference(episode)
    contact = {k: ref[k] for k in ("focused_object", "last_clear_frame", "first_evidence_frame",
                                   "closure_onset_frame", "relation")}
    lower = upper = None
    relation = ref["relation"]
    # The human approach adjudication refers to the original alarm, and can
    # never be borrowed for another algorithm or another stopping time.
    adjudicated = bool(alarm and alarm["frame"] == ref["published_first_alarm_frame"]
                       and alarm["selected_object"] == ref["published_first_alarm_object"]
                       and alarm["selected_object"] == ref["focused_object"])
    if adjudicated and relation in ("same_approach", "after_first_wrong_contact"):
        lower = contact["last_clear_frame"] - alarm["frame"]
        upper = contact["first_evidence_frame"] - alarm["frame"]
    if alarm is None:
        status = "no_alarm"
    elif relation == "control":
        status = "control_alert"
    elif not adjudicated:
        status = "requires_approach_adjudication"
    elif relation == "other_approach":
        status = "wrong_approach"
    elif relation == "after_first_wrong_contact" or (upper is not None and upper <= 0):
        status = "already_in_contact"
    elif lower is not None and lower > 0:
        status = "strictly_before"
    else:
        status = "contact_boundary_uncertain"
    eligible = ref["group"] == "wrong_choice" and relation == "same_approach" and adjudicated
    confirmed = bool(eligible and _reaches(lower, budget_ms))
    possible = bool(eligible and _reaches(upper, budget_ms))
    timeline = []
    if alarm:
        timeline.append({"frame": alarm["frame"], "kind": "first_warning", "stage": "causal",
                         "object": alarm["selected_object"], "source": alarm["source"]})
    for key in ("last_clear_frame", "first_evidence_frame", "closure_onset_frame"):
        frame = contact[key]
        if frame is not None:
            timeline.append({"frame": frame, "kind": key, "stage": "retrospective_only",
                             "object": ref["focused_object"],
                             "source": "encoder_annotation" if key == "closure_onset_frame" else "visual_annotation"})
    for row in timeline:
        row["t_s"] = _seconds(row["frame"])
        row["gripper"] = _encoders().get((episode, row["frame"]))
    return {
        "episode": episode, "expected_object": _one("registered.csv", episode)["expected"],
        "n_frames": int(align["n_frames"]), "sampled_frames": n, "protocol": PROTOCOL,
        "revision": REVISION, "decision_mode": "passive_replay", "actuator_present": False,
        "rates": {"camera_fps": FPS, "evaluations_hz": FPS // 3},
        "first_alarm": alarm, "contact": contact, "verdict": ref["terminal_verdict"],
        "status": status, "retrospective": ref, "timeline": sorted(timeline, key=lambda r: r["frame"]),
        "budget_assessment": {"budget_ms": budget_ms, "lower_frames": lower, "upper_frames": upper,
                              "lower_s": _seconds(lower), "upper_s": _seconds(upper),
                              "confirmed": confirmed, "possible_including_confirmed": possible,
                              "eligible": bool(eligible), "physically_prevented": None},
    }


def summarize(budget_ms: int = 500):
    _budget(budget_ms)
    episodes = [replay_episode(ep, budget_ms) for ep in episode_ids()]
    def ids(rows):
        return [r["episode"] for r in rows]
    wrong = [r for r in episodes if r["retrospective"]["group"] == "wrong_choice"]
    definite = ids(r for r in wrong if r["budget_assessment"]["confirmed"])
    possible = ids(r for r in wrong if r["budget_assessment"]["possible_including_confirmed"])
    return {
        "episodes": len(episodes), "budget_ms": budget_ms, "wrong_choice_count": len(wrong),
        "groups": dict(Counter(r["retrospective"]["group"] for r in episodes)),
        "statuses_wrong": dict(Counter(r["status"] for r in wrong)),
        "endpoint_verdicts": dict(Counter(r["verdict"] for r in episodes)),
        "confirmed": len(definite), "possible_including_confirmed": len(possible),
        "confirmed_episodes": definite, "additional_possible_episodes": [ep for ep in possible if ep not in definite],
        "correct_endpoint_with_warning": ids(r for r in episodes if r["retrospective"]["group"] == "correct_endpoint" and r["first_alarm"]),
        "incomplete_with_warning": ids(r for r in episodes if r["retrospective"]["group"] == "incomplete" and r["first_alarm"]),
        "physical_stops_recorded": 0, "physically_prevented": None,
    }


def export_evidence(episode: int, target: Path, budget_ms: int = 500):
    """Export available stills and the replayed causal trace separately from the audit."""
    result = replay_episode(episode, budget_ms)
    target = Path(target)
    target.mkdir(parents=True, exist_ok=True)
    outputs = []
    artifact = DATA.joinpath(f"episode_{episode}.jpg")
    if artifact.is_file():
        image = target / f"SO101_{episode}_frames.jpg"
        image.write_bytes(artifact.read_bytes())
        outputs.append(image)
    trace = target / f"SO101_{episode}_online.jsonl"
    with trace.open("w", encoding="utf-8") as handle:
        for event in events_for_episode(episode):
            handle.write(json.dumps(event, ensure_ascii=False, allow_nan=False) + "\n")
    audit = target / f"SO101_{episode}_retrospective.json"
    audit.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return [*outputs, trace, audit]


def contract_events(episode):
    """Replay until the first operational alarm, using a synthetic replay clock.

    A hypothesis starts with the first qualifying geometric candidate frame.
    Its scoped proposal carries the original target unchanged. The operator's
    mandate is never derived from the selected object. Offline reference labels
    and the later outcome cannot enter this path.
    """
    from .contract import Event

    expected = _one("registered.csv", episode)["expected"]
    case = f"SO101/{episode}"
    operation = case + "/transfer"
    clock = f"{case}/replay-clock-ms"
    command_source = f"{operation}/recorded_instruction"
    root = f"{case}/task_metadata"
    def make(approach, frame, resource, kind, value, source, roots, suffix):
        time = round(frame * 1000 / FPS)
        return Event(case, operation, approach, resource, "v1", "approach", kind, value,
                     source, roots, time, time, clock, f"{case}/{suffix}/{frame}")
    yield make(f"{operation}/unassigned", 0, expected, "proposal", "attempt", command_source,
               (root,), "initial-proposal")
    for row in events_for_episode(episode):
        hyp = row["approach_hypothesis_id"]
        if row["streak"] == 1:
            yield make(hyp, row["frame"], expected, "proposal", "attempt", command_source,
                       (root,), "scoped-proposal")
        if row["selected_object"]:
            yield make(hyp, row["frame"], row["selected_object"], "observation", "observed",
                       row["source"], tuple(row["input_roots"]), "camera")
        if row["first_warning"]:
            break


def retrospective_contract_events(episode):
    """Retrospective, target-independent evidence from the terminal video window.

    Its review is available after closing the recorded episode. The camera
    cannot identify which individual approach led to the measured endpoint.
    'unknown' binds to the queried target and makes no observation of it.
    """
    from .contract import Event

    registration = _one("registered.csv", episode)
    align = _one("alignment.csv", episode)
    witness = _json("endpoint_witnesses.json")[str(episode)]
    observed = endpoint_object(witness)
    case = f"SO101/{episode}"
    operation = case + "/transfer"
    source = f"spa-bench:{REVISION}:middle:{episode}"
    kind, value = ("observation", "unknown") if observed == "UNKNOWN" else ("effect", "applied")
    target = registration["expected"] if observed == "UNKNOWN" else f"{observed}_{witness['assay']}"
    # Only the review clock models availability; no online sensor/enforcement clock is asserted.
    end_ms = round(int(align["n_frames"]) * 1000 / FPS)
    yield Event(case, operation, operation+"/terminal-unattributed", target, "v1",
                "endpoint_review", kind, value, source+"/terminal-assay",
                (source, source+"/initial_scene_labels"), round(1000 * max(witness["sample_s_from_start"])),
                end_ms, f"{case}/offline-review-clock-ms", f"{case}/endpoint-review")
