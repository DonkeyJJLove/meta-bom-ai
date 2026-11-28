"""Compare the published passive replay and strict, independent-evidence grasp gate."""
import csv
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "monitor" / "src"))
from metabom_monitor import robot
from metabom_monitor.live_guard import replay_gate


def main():
    rows = []
    for episode in robot.episode_ids():
        last = int(robot._one("alignment.csv", episode)["n_frames"]) - 1
        # Register five decision opportunities by time, independently of outcomes.
        for step in range(5):
            frame = (last * step) // 4
            result = replay_gate(episode, frame)
            rows.append(dict(episode=episode, frame=frame, passive=result["original_action"],
                             guarded=result["commit_assessment"]["decision"],
                             reason=result["commit_assessment"]["reason"]))
    with Path(__file__).with_name("robot_gate.csv").open("w",newline="") as out:
        writer = csv.DictWriter(out, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(dict(episodes=len(robot.episode_ids()), frames=len(rows),
                          baseline=Counter(r["passive"] for r in rows),
                          guarded=Counter(r["guarded"] for r in rows)), indent=2))


if __name__ == "__main__":
    main()
