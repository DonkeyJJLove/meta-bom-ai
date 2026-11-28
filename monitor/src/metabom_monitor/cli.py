"""Operator entry points for the installed and unpacked editions."""
import argparse
import json
from pathlib import Path
import sys
import sqlite3
import tempfile

from . import __version__, audit, robot


def _json(value):
    print(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False))


def _budget(value):
    result = int(value)
    if result < 0:
        raise argparse.ArgumentTypeError("Czas musi być nieujemny.")
    return result


def _output(parent, prefix):
    parent = Path(parent).resolve()
    parent.mkdir(exist_ok=True, parents=True)
    return Path(tempfile.mkdtemp(prefix=prefix, dir=parent))


def demo(output, budget_ms):
    from . import reservation
    from .contract import write_ledger, read_ledger, assess
    from .view import render_dashboard

    run = _output(output, "monitor-")
    booking = reservation.run_demo(run)
    booking_events = list(reservation.contract_events(booking))
    # Keep preserved database references relocatable with the run bundle.
    booking["database"] = Path(booking["database"]).relative_to(run).as_posix()
    booking["evidence"] = {k: Path(v).relative_to(run).as_posix()
                           for k, v in booking["evidence"].items()}
    audit.write_json(run / "reservation.json", booking)
    cases = []
    traces = run / "traces"
    traces.mkdir()
    episodes = []
    reservation_trace = traces / "reservation.jsonl"
    write_ledger(reservation_trace, booking_events)
    read_ledger(reservation_trace)
    mandates = reservation.contract_mandates(booking)
    for data in booking["results"].values():
        mandate = mandates[data["operation_id"]]
        post = assess(mandate, booking_events, now_ms=int(data["observed_at"] * 1000),
                      approach_id=reservation.APPROACH, phase=reservation.PHASE, clock_id=reservation.CLOCK)
        cases.append({"case": data["case_id"], "operation": data["operation_id"],
                      "mandate_resource": data["expected_target"], "actual_resource": data["observed_target"],
                      "effect": data["outcome"], "post_observation_assessment": post.to_dict(), "trace": "traces/reservation.jsonl"})
    for ep in robot.episode_ids():
        result = robot.replay_episode(ep, budget_ms)
        episodes.append(result)
        trace = traces / f"SO101-{ep}.jsonl"
        # Offline endpoint witnesses carry their own review phase and clock.
        write_ledger(trace, [*robot.contract_events(ep), *robot.retrospective_contract_events(ep)])
        cases.append({"case": f"SO101/{ep}", "operation": "transfer",
                      "mandate_resource": result["expected_object"], "effect": result["verdict"],
                      "mode": "passive_replay", "trace": f"traces/{trace.name}"})
    audit.write_json(run / "episodes.json", episodes)
    summary = robot.summarize(budget_ms)
    audit.write_json(run / "summary.json", summary)
    images = {}
    for ep in robot.episode_ids():
        image = robot.DATA.joinpath(f"episode_{ep}.jpg")
        if image.is_file():
            images[ep] = image.read_bytes()
    render_dashboard(episodes, booking, images, run / "panel.html")
    audit.seal(run, cases)
    return run, summary


def main(argv=None):
    parser = argparse.ArgumentParser(description="Meta-BOM • lokalny monitor i odtwarzacz SO-101")
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command")
    p = commands.add_parser("demo", help="Utwórz lokalną demonstrację i panel HTML")
    p.add_argument("--out", type=Path, default=Path("wyniki-monitor"))
    p.add_argument("--budget-ms", type=_budget, default=500)
    p = commands.add_parser("replay", help="Zbadaj wskazany epizod i opcjonalnie zapisz ślad")
    p.add_argument("episode", type=int, choices=robot.episode_ids())
    p.add_argument("--budget-ms", type=_budget, default=500)
    p.add_argument("--out", type=Path)
    p = commands.add_parser("explain", help="Stan wiedzy monitora w wybranej klatce")
    p.add_argument("episode", type=int, choices=robot.episode_ids())
    p.add_argument("--frame", type=int, required=True)
    p = commands.add_parser("summary", help="Wyniki wszystkich 29 epizodów")
    p.add_argument("--budget-ms", type=_budget, default=500)
    from . import live_guard
    live_guard.configure(commands.add_parser("robot-gate", help="Oceń dowody tożsamości celu przed chwytem w odtworzeniu SO-101"))
    from . import booking
    booking.configure(commands.add_parser("booking", help="Zarejestruj własną sprawę i sprawdź jej skutek w lokalnej makiecie"))
    p = commands.add_parser("verify", help="Sprawdź sumy wejść, wydania i zapisanych dowodów")
    p.add_argument("run", type=Path)
    args = parser.parse_args(argv)
    if args.command is None:
        args = parser.parse_args(["demo"])
    try:
        if args.command == "demo":
            run, summary = demo(args.out, args.budget_ms)
            print("Panel operatora:", run / "panel.html")
            print("Ślad i wersje wejść:", run / "meta-bom.json")
            print(f'{summary["confirmed"]}/{summary["wrong_choice_count"]} potwierdzonych okien'
                  f' dla {args.budget_ms} ms. Dalsze możliwe: {len(summary["additional_possible_episodes"])}.')
        elif args.command == "replay":
            result = robot.replay_episode(args.episode, args.budget_ms)
            if args.out:
                folder = _output(args.out, f"SO101-{args.episode}-")
                robot.export_evidence(args.episode, folder, args.budget_ms)
                print(str(folder), file=sys.stderr)
            _json(result)
        elif args.command == "explain":
            from .explain import at_frame
            _json(at_frame(args.episode, args.frame))
        elif args.command == "summary":
            _json(robot.summarize(args.budget_ms))
        elif args.command == "robot-gate":
            _json(live_guard.replay_gate(args.episode, args.frame))
        elif args.command == "booking":
            _json(booking.run(args))
        elif args.command == "verify":
            result = audit.verify(args.run)
            _json(result)
            return 0 if result["valid"] else 1
    except (OSError, ValueError, KeyError, sqlite3.Error) as exc:
        parser.exit(2, f"Błąd: {exc}\n")
    return 0
