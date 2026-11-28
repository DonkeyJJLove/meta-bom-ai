"""Sprawdzenie pomiarów z publicznych, przypiętych logów rzeczywistych SO-101."""

import argparse
import csv
import hashlib
import json
import math
import re
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import Request, urlopen

DATA = Path(__file__).resolve().parents[1] / "dane"
RAW = "https://raw.githubusercontent.com/"
ARM = "https://github.com/cdh290718-oss/robotic-arm/blob/7b27ae826280dc1089b565442870ff4de77f5a72/"
E186 = "rokbenko/quackd/9820c981f33a4c218269dc455641a27e1a124c39/docs/examples/lerobot/e186/log/record.json"
E186_SHA256 = "0b90595f961ccfc101b348b3519d486491818831fa440eaf337d9d269a22d27a"
CONTROLLED_AXES = (0, 1, 2, 3, 5)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load_record(raw_path, expected, cache, offline):
    require(bool(re.fullmatch(r"[0-9a-f]{64}", expected)), "Nieprawidłowa suma SHA-256")
    path = cache / (expected + ".json")
    if path.exists():
        content = path.read_bytes()
    else:
        if offline:
            raise FileNotFoundError(f"Brakuje kopii {path}; najpierw pobierz źródła.")
        request = Request(RAW + raw_path, headers={"User-Agent": "so101-meta-bom-stop"})
        with urlopen(request, timeout=30) as response:
            content = response.read()
    require(hashlib.sha256(content).hexdigest() == expected, f"Niezgodna suma SHA-256 dla {raw_path}")
    data = json.loads(content)
    if not path.exists():
        cache.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=cache, delete=False) as temp:
            temp.write(content)
        Path(temp.name).replace(path)
    return data


def csv_rows(name):
    with (DATA / name).open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def arm_record(row, cache, offline):
    url = row["source"]
    require(url.startswith(ARM), f"Nieoczekiwane źródło: {url}")
    relative = url.removeprefix(ARM)
    require(Path(relative).parent.name == row["run_id"], "Adres i identyfikator próby różnią się")
    raw_path = ARM.removeprefix("https://github.com/").replace("/blob/", "/") + relative
    return load_record(raw_path, row["summary_sha256"], cache, offline)


def number_matches(actual, recorded, field, tolerance=1e-8):
    require(math.isclose(actual, float(recorded[field]), abs_tol=tolerance, rel_tol=0),
            f"{recorded['run_id']}: niezgodność {field}: pomiar {actual}, tabela {recorded[field]}")


def check_stops(cache, offline):
    rows = csv_rows("tracking_stops.csv")
    require(len(rows) == len({r["run_id"] for r in rows}) == 7, "Oczekiwano siedmiu osobnych przebiegów")
    for row in rows:
        record = arm_record(row, cache, offline)
        run = row["run_id"]
        require(record["mode"] == "execute" and record["stop_reason"] == "exception", f"{run}: inny przebieg")
        threshold = re.search(r"Measured tracking error exceeds ([0-9.]+) degrees", record["error"])
        require(threshold is not None, f"{run}: brak alarmu śledzenia")
        number_matches(float(threshold.group(1)), row, "tracking_threshold_deg")
        number_matches(record["control_ticks"], row, "control_cycles")
        hold = record["stop_hold"]
        require(hold["goal_readback_confirmed"] is True and row["hold_setpoint_confirmed"] == "True",
                f"{run}: brak potwierdzenia celu HOLD")
        failure = record.get("failed_measurement")
        if failure:
            number_matches(failure["time"], row, "failed_sensor_sample_s")
            require(len(hold["raw_goal"]) == len(failure["raw_present"]) == 6, f"{run}: brak odczytu sześciu osi")
            delta = [goal - observed for goal, observed in zip(hold["raw_goal"], failure["raw_present"])]
            require(delta == json.loads(row["delta_encoder_ticks_alarm_to_hold_target_6_axes"]),
                    f"{run}: niezgodność zmiany pozycji")
        else:
            require(not row["failed_sensor_sample_s"] and not row["delta_encoder_ticks_alarm_to_hold_target_6_axes"],
                    f"{run}: w źródle brakuje pary pomiarów")
    print(f"HOLD po błędzie śledzenia: {len(rows)} potwierdzonych zapisów celu w {len(rows)} przebiegach.")


def check_elbow(cache, offline):
    rows = csv_rows("elbow_hold_checks.csv")
    require(len(rows) == 2 and {r["direction"] for r in rows} == {"-1", "1"} and
            len({r["source"] for r in rows}) == 1, "Oczekiwano dwóch kierunków jednej próby łokcia")
    record = arm_record(rows[0], cache, offline)
    trials = {entry["direction"]: entry for entry in record["trials"]}
    for row in rows:
        require(row["summary_sha256"] == rows[0]["summary_sha256"] and row["run_id"] == rows[0]["run_id"],
                "Kierunki łokcia muszą pochodzić z tego samego zapisu")
        direction = int(row["direction"])
        trial = trials[direction]
        before, after = trial["samples"][-2:]
        require((before["phase"], after["phase"]) == ("before_step", "hold_check"), "Brak pary próbek HOLD")
        goal = trial["hold"]["raw_goal"]
        require(trial["hold"]["goal_readback_confirmed"] is True, "Brak potwierdzenia zadanego położenia")
        for axis in (2, 5):
            require(before["position"][axis] == goal[axis], "Pozycja badanego przegubu i cel HOLD różnią się")
        interval_ms = 1000 * (after["time"] - before["time"])
        elbow_ticks = after["position"][2] - goal[2]
        gripper_ticks = after["position"][5] - goal[5]
        degrees = elbow_ticks * 360 / 4095
        number_matches(before["time"], row, "threshold_sample_s")
        number_matches(after["time"], row, "hold_check_sample_s")
        number_matches(interval_ms, row, "measured_sample_interval_ms", 0.00005)
        number_matches(elbow_ticks, row, "measured_elbow_minus_hold_target_ticks")
        number_matches(degrees, row, "measured_elbow_minus_hold_target_deg")
        number_matches(gripper_ticks, row, "measured_gripper_minus_hold_target_ticks")
        settled = all(abs(after["position"][i] - goal[i]) <= 2 for i in CONTROLLED_AXES)
        require(str(settled) == row["within_two_ticks_on_controlled_axes"], "Niezgodność kryterium tolerancji")
        print(f"Łokieć {direction:+d}: odstęp {interval_ms:.4f} ms, zmiana {elbow_ticks:+d} ({degrees:+.3f}°), "
              f"chwytak {gripper_ticks:+d}, w tolerancji: {'tak' if settled else 'nie'}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=Path.home() / ".cache" / "so101-meta-bom-stop",
                        help="katalog pobranych plików JSON (nazwa = SHA-256)")
    parser.add_argument("--offline", action="store_true", help="użyj wyłącznie zapisanych plików")
    options = parser.parse_args()
    try:
        record = load_record(E186, E186_SHA256, options.cache, options.offline)
        timing = record["session"]["drive"]["brake_ms"]
        require(record["transport"] == "real" and timing["n"] == 1 and timing["p50"] == 20.4,
                "Nie potwierdzono pojedynczej interwencji E186 w raportowanym czasie")
        print(f"E186: naciśnięcie klawisza do wysłania STOP: {timing['p50']} ms (n={timing['n']}).")
        check_stops(options.cache, options.offline)
        check_elbow(options.cache, options.offline)
    except (ValueError, OSError, KeyError, IndexError, TypeError) as error:
        parser.exit(1, f"Błąd weryfikacji: {error}\n")


if __name__ == "__main__":
    main()
