"""Build per-episode inspection cards from the pinned recordings and audited time windows."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
import subprocess
from PIL import Image, ImageDraw, ImageFont

from metabom_monitor import robot


def get_frame(source, align, camera, frame):
    first = round(float(align[f"{camera}_offset_s"]) * robot.FPS)
    video = source / f"{camera}{align[f'{camera}_shard']}.mp4"
    position = max(0, (first + frame - 0.1) / robot.FPS)
    cmd = ["ffmpeg", "-nostdin", "-loglevel", "error", "-threads", "1", "-ss", f"{position:.8f}",
           "-i", str(video), "-frames:v", "1", "-threads", "1", "-f", "image2pipe", "-vcodec", "png", "-"]
    image = subprocess.run(cmd, check=True, capture_output=True).stdout
    with Image.open(BytesIO(image)) as im:
        return im.convert("RGB")


def build(source, out, ep):
    result = robot.replay_episode(ep)
    align = robot._one("alignment.csv", ep)
    first = result["first_alarm"]
    contact = result["contact"]
    samples = [(first["frame"] if first else 0, "Alarm" if first else "Start • brak alarmu"),
               (contact["last_clear_frame"], "Widoczny odstęp"), (contact["first_evidence_frame"], "Dowód kontaktu")]
    samples.sort(key=lambda x: x[0])
    font = ImageFont.truetype("DejaVuSans.ttf", 17)
    bold = ImageFont.truetype("DejaVuSans-Bold.ttf", 18)
    card = Image.new("RGB", (1080, 620), "#f6f7f3")
    draw = ImageDraw.Draw(card)
    draw.text((15,10),f"SO-101  /  epizod {ep}    •    cel  {result['expected_object']}",font=bold,fill="#14383a")
    draw.text((15,39),f"Pierwszy alarm  {first['selected_object'] if first else 'brak'}    •    badany kontakt  {contact['focused_object']}",font=font,fill="#14383a")
    for col,(frame,label) in enumerate(samples):
        x=col*355+12
        draw.text((x,77),label,font=bold,fill="#033f39")
        draw.text((x,104),f"{frame} kl.   /   {frame / robot.FPS:.2f} s".replace(".",","),font=font,fill="#304b45")
        for height,camera in [(140,"middle"),(375,"wrist")]:
            if ep==541 and camera=="wrist":
                draw.text((x,height+50),"Poza oceną kontaktu",font=font,fill="#535b58")
                continue
            im=get_frame(source,align,camera,frame)
            # Equal full camera crops in each column; preserve complete table area.
            im.thumbnail((340,220))
            card.paste(im,(x+(340-im.width)//2,height))
    draw.text((16,597),"Góra • kamera stała.   Dół • kamera nadgarstkowa.   Spa-Bench / czas od początku epizodu.",font=font,fill="#304b45")
    card.save(out / f"episode_{ep}.jpg",quality=82)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path); p.add_argument("out",type=Path)
    p.add_argument("--episodes",nargs="+",type=int)
    a=p.parse_args(); a.out.mkdir(parents=True,exist_ok=True)
    episodes=a.episodes or robot.episode_ids()
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(lambda ep: build(a.source,a.out,ep),episodes))


if __name__=="__main__":
    main()
