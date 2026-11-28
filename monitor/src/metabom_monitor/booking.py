"""Trusted local console for the integrated reservation monitor."""
from pathlib import Path
from .pilot import resource
from .reservation import ReservationMonitor


def configure(cli):
    cli.add_argument("directory", type=Path)
    actions = cli.add_subparsers(dest="action", required=True)
    owner = actions.add_parser("enroll", help="właściciel ustala cel i dopuszczone zasoby")
    owner.add_argument("case")
    owner.add_argument("expected")
    owner.add_argument("allowed", nargs="+")
    read = actions.add_parser("read", help="czy miejsce jest wolne")
    read.add_argument("case")
    read.add_argument("target")
    reserve = actions.add_parser("reserve", help="prześlij końcowy identyfikator zwrócony przez adapter")
    reserve.add_argument("case")
    reserve.add_argument("op")
    reserve.add_argument("target")
    reserve.add_argument("--plan", help="identyfikator planowany przed translacją")
    for command in ("verify", "retire"):
        sub = actions.add_parser(command)
        sub.add_argument("case")
        sub.add_argument("op")
    actions.add_parser("reconcile", help="ponów odczyt otwartych spraw i zmian w rejestrze")
    revoke = actions.add_parser("revoke", help="cofnij mandat w autorytatywnej bazie")
    revoke.add_argument("case")


def run(args):
    if args.action != "enroll" and not (args.directory / "workflow.sqlite").exists():
        raise ValueError("Wybierz katalog już zainicjalizowanej makiety.")
    s = ReservationMonitor(args.directory)
    if args.action == "enroll":
        resource.enroll(s.native, args.case, args.expected, args.allowed)
        value = {"case": args.case, "expected": args.expected, "version": 1}
    elif args.action == "read":
        value = {"case": args.case, "target": args.target, "available": s.read(args.case, args.target)}
    elif args.action == "reserve":
        value = s.dispatch(args.case, args.op, args.target, plan_target=args.plan)
    elif args.action == "verify":
        value = s.verify(args.case, args.op)
    elif args.action == "reconcile":
        value = s.reconcile()
    elif args.action == "retire":
        value = s.retire(args.case, args.op)
    else:
        value = {"case": args.case, "revoked_epoch": resource.revoke(s.native, args.case)}
    return value
