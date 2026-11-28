"""Regenerate endpoint readouts directly on the joint camera and encoder window."""
import argparse
import csv
import json
from pathlib import Path
from . import frozen_can_end as can
from . import frozen_sharpener_end as sharp


def generate(source):
    data = Path(__file__).resolve().parent
    with (data / "centers.csv").open() as handle:
        centers = {int(r["ep"]):r for r in csv.DictReader(handle)}
    with (data / "alignment.csv").open() as handle:
        alignment = list(csv.DictReader(handle))
    result = {}
    for row in alignment:
        ep = int(row["episode"])
        video = source / f"middle{row['middle_shard']}.mp4"
        start = float(row["middle_offset_s"])
        end = start + int(row["n_frames"]) / 30
        if ep in centers:
            times = [end - i/4 for i in (5,4,3,2,1)]
            base = sharp.counts(sharp.capture(video, start+.2), centers[ep])
            counts = [sharp.counts(sharp.capture(video,t),centers[ep]) for t in times]
            votes = [sharp.get_sample(base, sample) for sample in counts]
            witness = dict(assay="sharpener", initial=base, counts=counts, votes=votes)
        else:
            times = [end-offset for offset in (1.2,.7,.2)]
            readings = can.evaluate(video,[dict(episode=ep,start=start,end=end)])[0]
            witness = dict(assay="can", bbox_origin_xy=[readings["x"],readings["y"]],
                           template_corr=readings["corr"], initial=readings["initial"],
                           counts=readings["readings"], votes=[r[2] for r in readings["readings"]])
        witness["sample_s_from_start"] = [round(t-start,6) for t in times]
        result[str(ep)] = witness
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path);p.add_argument("output",type=Path)
    a=p.parse_args()
    a.output.write_text(json.dumps(generate(a.source),indent=2)+"\n")


if __name__=="__main__":
    main()
