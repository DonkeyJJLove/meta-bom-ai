"""Verify the release fingerprints and the executors for the actual result shards."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "przyklady/agent-zamawiajacy"))
sys.path.insert(0, str(ROOT / "monitor/src"))
import agent
from metabom_monitor.pilot import resource


RELEASE = "f92364429124e249e81e03e9ad486a1bbedc2c1e"
RELEASE_SOURCES = {
    "przyklady/agent-zamawiajacy/agent.py": "5f0b4ef86a8d861107f5d0210033a6760325d1ccbf9955ccdaae662e9a5d75ab",
    "monitor/src/metabom_monitor/pilot/resource.py": "d9ddd18f23ada22a56138adbf70deadf1573c3136978c790a6aadeaeb949afef",
    "przyklady/ksiega-m7/ledger.py": "a0512854b16c01dfb9fc8b275877398d956534b4ec63b06a3ac778fc13cee89f",
    "monitor/src/metabom_monitor/live_guard.py": "f28568626ae6a53b9b333f56413a98d16808df896ac5887a562cf7341ec49208",
    "monitor/src/metabom_monitor/contract.py": "1ac16dc34d300ae97215a818ec3eac9f64c10538cbd8451ab58dc9fa72dbb379",
}


def sha(value):
    data = value.read_bytes() if isinstance(value, Path) else value
    return hashlib.sha256(data).hexdigest()


def equal(left, right, label):
    if left != right:
        raise ValueError(f"{label}: digest or configuration mismatch")


def verify(directory):
    domains = ("shop", "booking", "m7", "robot")
    indexes = {name: json.loads((directory / name / "index.json").read_text()) for name in domains}
    for path, wanted in RELEASE_SOURCES.items():
        equal(sha(ROOT / path), wanted, path)

    shop = indexes["shop"]
    shop_schema = agent.SCHEMA + "\n" + ";\n".join(agent.ORDER_GUARDS) + ";\n"
    equal(shop["agent_sha256"], sha(Path(agent.__file__)), "shop source")
    equal(shop["schema_sha256"], sha(shop_schema.encode()), "shop SQL")
    equal(shop["source_sha256"], sha(HERE / "shop.c"), "shop executor")

    booking = indexes["booking"]
    equal(booking["sqlite_module_sha256"], sha(Path(resource.__file__)), "booking source")
    equal(booking["schema_sha256"], sha(resource.SCHEMA.encode()), "booking SQL")
    equal(booking["runner_sha256"], sha(HERE / "booking.c"), "booking executor")

    ledger = ROOT / "przyklady/ksiega-m7/ledger.py"
    pay = indexes["m7"]
    equal(pay["ledger_sha256"], sha(ledger), "M7 source")
    assignments = [node for node in ast.parse(ledger.read_text()).body if isinstance(node, ast.Assign)]
    nodes = [node for node in assignments if getattr(node.targets[0], "id", None) == "SCHEMA"]
    if len(nodes) != 1:
        raise ValueError("M7 schema assignment is missing or ambiguous")
    schema = ast.literal_eval(nodes[0].value).encode()
    equal(pay["schema_sha256"], sha(schema), "M7 SQL")
    combined = (HERE / "m7.c").read_bytes() + (HERE / "m7_sqlite.h").read_bytes() + schema
    equal(pay["source_signature"], sha(combined), "M7 executor")

    gate = ROOT / "monitor/src/metabom_monitor/live_guard.py"
    gate_sources = (gate, gate.with_name("contract.py"))
    gate_index = indexes["robot"]
    equal(gate_index["generator_sha256"], sha(HERE / "robot.py"), "robot executor")
    equal(gate_index["gate_source_sha256"], {f.name: sha(f) for f in gate_sources}, "robot source")

    versions = {name: set() for name in ("shop", "booking", "m7")}
    manifests = {name: 0 for name in domains}
    for name, index in indexes.items():
        for shard in index["shards"]:
            path = (directory / name / shard["path"]).with_suffix(".json")
            sidecar = json.loads(path.read_text())
            for key, value in shard.items():
                equal(sidecar[key], value, f"{path}: {key}")
            if name == "booking":
                for key in ("seed", "runner_sha256", "schema_sha256", "sqlite_module_sha256"):
                    equal(sidecar[key], index[key], f"{path}: {key}")
            elif name == "m7":
                equal(sidecar["source_signature"], index["source_signature"], str(path))
            elif name == "shop":
                equal(sha(directory / name / shard["sample"]), shard["sample_sha256"], str(path))
            if name in versions:
                versions[name].add(sidecar["sqlite"])
            manifests[name] += 1
    return {
        "release": RELEASE,
        "source_sha256": RELEASE_SOURCES,
        "per_shard_manifests_matched": manifests,
        "observed_native_sqlite_versions": {name: sorted(values) for name, values in versions.items()},
        "source_and_fixture_fingerprints_matched": True,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.directory), indent=2))
