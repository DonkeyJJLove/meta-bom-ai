"""Re-extract the published camera and encoder streams from their pinned bytes."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys


def digest(path):
    with path.open("rb") as stream:
        h = hashlib.sha256()
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path, help="folder containing the six pinned source files")
    p.add_argument("out", type=Path, help="folder for reconstructed files and comparison report")
    args = p.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    src = args.source.resolve()
    data = Path(__file__).resolve().parent
    sources = {}
    for line in (data / "source.sha256").read_text().splitlines():
        expected, name = line.split()
        got = digest(src / name)
        if got != expected:
            raise SystemExit(f"Source mismatch: {name}")
        sources[name] = got

    def run(script, *arguments):
        subprocess.run([sys.executable, str(data / script), *map(str, arguments)], check=True)

    run("frozen_encoders.py", src / "data19.parquet", src / "ep.parquet", out)
    run("frozen_detector.py", "extract", "--videos", src, "--episodes", data / "episodes.json",
        "--out", out / "tips.json")
    run("frozen_detector.py", "predict", "--episodes", data / "episodes.json",
        "--tips", out / "tips.json", "--points", data / "points.csv", "--out", out / "trace.csv")
    run("frozen_firsts.py", out / "trace.csv", data / "registered.csv", out / "alignment.csv",
        out / "firsts.csv", out / "trace_aligned.csv")
    subprocess.run([sys.executable, "-m", "metabom_monitor.robotdata.reproduce_endpoint",
                    str(src), str(out / "endpoint_witnesses.json")], check=True)
    expected = json.loads((data / "baseline_sha256.json").read_text())
    got = {name: digest(out / name) for name in expected}
    failed = [name for name in got if got[name] != expected[name]]
    result = {"source_sha256": sources, "derived_sha256": got, "failed": failed}
    (out / "raw_reproduction.json").write_text(json.dumps(result, indent=2) + "\n")
    if failed:
        raise SystemExit(f"Reproduction mismatch: {failed}")
    print(f"Verified {len(sources)} sources and {len(got)} reconstructed files.")


if __name__ == "__main__":
    main()
