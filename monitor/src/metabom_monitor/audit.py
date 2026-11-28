"""Inventory the installed monitor, inputs, and evidence bundle for one run."""
import hashlib
import json
from importlib.resources import files
from pathlib import Path

from . import __version__

PROFILE = "meta-bom/monitor/1"


def write_json(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2,
                                     sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")


def fingerprint(stream):
    digest = hashlib.sha256()
    for chunk in iter(lambda: stream.read(131072), b""):
        digest.update(chunk)
    return digest.hexdigest()


def _files_under(root, prefix="", *, skip_python_cache=False):
    for entry in sorted(root.iterdir(), key=lambda item: item.name):
        if skip_python_cache and (entry.name == "__pycache__" or entry.name.endswith((".pyc", ".pyo"))):
            continue
        name = prefix + entry.name
        if isinstance(entry, Path) and entry.is_symlink():
            raise ValueError(f"Nieoczekiwany odsyłacz w plikach przebiegu: {name}")
        if entry.is_dir():
            yield from _files_under(entry, name + "/", skip_python_cache=skip_python_cache)
        elif entry.is_file():
            yield name, entry


def inventory(root, *, skip_python_cache=False):
    result = {}
    for name, entry in _files_under(root, skip_python_cache=skip_python_cache):
        with entry.open("rb") as source:
            result[name] = fingerprint(source)
    return result


def seal(run, summaries):
    run = Path(run)
    outputs = inventory(run)
    if "meta-bom.json" in outputs:
        raise FileExistsError("Ten przebieg ma już zapisany manifest.")
    write_json(run / "meta-bom.json", {
        "profile": PROFILE,
        "monitor_version": __version__,
        "evidence_files": outputs,
        "runtime_and_inputs": inventory(files("metabom_monitor"), skip_python_cache=True),
        "cases": summaries,
        "physical_stop_channel": None,
        "integrity_scope": "Local SHA-256 snapshot. The manifest has no external signature.",
    })


def verify(run):
    run = Path(run)
    with (run / "meta-bom.json").open(encoding="utf-8") as src:
        manifest = json.load(src)
    if manifest.get("profile") != PROFILE:
        raise ValueError("Nieznany profil Meta-BOM.")
    problems = []
    actual = {k:v for k,v in inventory(run).items() if k != "meta-bom.json"}
    for name, current in (("evidence_files", actual),
                          ("runtime_and_inputs", inventory(files("metabom_monitor"), skip_python_cache=True))):
        expected = manifest.get(name)
        if not isinstance(expected, dict) or not expected:
            raise ValueError(f"Brak indeksu {name}.")
        for path in sorted(set(current) | set(expected)):
            if current.get(path) != expected.get(path):
                problems.append(f"{name}/{path}")
    return {"valid": not problems, "differences": problems,
            "files": len(actual), "runtime_inputs": len(manifest["runtime_and_inputs"])}
