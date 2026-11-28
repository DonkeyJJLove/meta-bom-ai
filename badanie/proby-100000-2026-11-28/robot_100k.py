"""Odtworzenie czterech warunków odbioru sygnału z epizodów SO-101."""

import argparse
import csv
import gzip
import hashlib
import itertools
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

MODES = ("pelny", "przerwa_3", "ubytki_05", "ubytki_20")
HEADER = (
    "id",
    "blok",
    "epizod",
    "warunek",
    "grupa",
    "n_wejsc",
    "n_usunietych",
    "maska_sha256",
    "klatka_alarmu",
    "obiekt_alarmu",
    "alarm_jak_w_pelnym",
    "to_samo_opisane_podejscie",
    "potwierdzone_500ms",
    "odczyt_koncowy",
    "wyslany_fizyczny_stop",
)
SEED = 20261128


def initialize(repo):
    global robot, episodes, streams
    sys.path.insert(0, str(Path(repo).resolve() / "monitor" / "src"))
    from metabom_monitor import robot

    episodes = robot.episode_ids()
    streams = {}
    for ep in episodes:
        result = robot.replay_episode(ep, 500)
        ref = result["retrospective"]
        alarm = result["first_alarm"]
        base = (alarm["frame"], alarm["selected_object"]) if alarm else (None, None)
        points = robot._rows("points.csv", ep)
        tips = [x for x in robot._json("tips.json")[str(ep)] if x[0] < result["n_frames"]]
        streams[ep] = (points, tips, result["expected_object"], ref, base)


def block(index):
    ep = episodes[index % len(episodes)]
    points, tips, expected, ref, base = streams[ep]
    size = len(tips)
    rng = random.Random(SEED + index)
    gap = rng.randrange(size - 2)
    draws = [rng.random() for _ in tips]
    masks = (
        bytes(size),
        bytes(gap <= i < gap + 3 for i in range(size)),
        bytes(x < 0.05 for x in draws),
        bytes(x < 0.20 for x in draws),
    )
    results = []
    for arm, (name, mask) in enumerate(zip(MODES, masks)):
        observations = (sample for sample, omit in zip(tips, mask) if not omit)
        hit, target = None, None
        # The first warning is latched by the original monitor. Later samples
        # cannot change its time or target. The full mask is retained by hash.
        for ev in robot.live_events(ep, observations, points, expected):
            if ev["physical_actuation"]:
                raise RuntimeError("Nieoczekiwany aktywny interfejs.")
            if ev["first_warning"]:
                hit, target = ev["frame"], ev["selected_object"]
                break
        same = (
            hit is not None
            and (hit, target)
            == (ref["published_first_alarm_frame"], ref["published_first_alarm_object"])
            and target == ref["focused_object"]
            and ref["relation"] == "same_approach"
        )
        lower = ref["last_clear_frame"]
        confirmed = bool(
            same
            and ref["group"] == "wrong_choice"
            and lower is not None
            and (lower - hit) * 1000 >= 500 * robot.FPS
        )
        results.append(
            (
                index * 4 + arm + 1,
                index,
                ep,
                name,
                ref["group"],
                size,
                mask.count(1),
                hashlib.sha256(mask).hexdigest(),
                hit,
                target,
                int((hit, target) == base),
                int(same),
                int(confirmed),
                ref["terminal_camera_observed"],
                0,
            )
        )
    return results


def chunk(bounds):
    return list(itertools.chain.from_iterable(block(i) for i in range(*bounds)))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("repo", type=Path)
    ap.add_argument("output", type=Path)
    ap.add_argument("--blocks", type=int, default=25000)
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()
    if args.blocks < 1 or args.workers < 1:
        ap.error("Liczba bloków i procesów musi być dodatnia.")
    part = args.output.with_suffix(".part")
    ranges = [(i, min(i + 40, args.blocks)) for i in range(0, args.blocks, 40)]
    with (
        ProcessPoolExecutor(
            max_workers=args.workers, initializer=initialize, initargs=(args.repo,)
        ) as pool,
        gzip.open(part, "wt", encoding="utf-8", newline="") as out,
    ):
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(HEADER)
        for batch in pool.map(chunk, ranges):
            writer.writerows(batch)
    part.replace(args.output)


if __name__ == "__main__":
    main()
