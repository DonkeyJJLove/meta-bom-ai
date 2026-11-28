"""Render the documented SO-101 episode 512 excerpt from the pinned camera files."""
import argparse
import hashlib
import subprocess as sp
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 1280, 720
FPS = 30
N = 310
FRAME_BYTES = 640 * 480 * 3
BG, FG, MUTED = '#102529', '#eff6ee', '#bdd0ca'
GRID, ACCENT, AMBER = '#54716e', '#8be3c4', '#ffb276'
DARK = '#132b2b'
FONT_DIR = Path('/usr/share/fonts/truetype/open-sans')
MONO = Path('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf')
HASHES = {
    'middle26.mp4': '7d4bb76f847934fc25bd5fafdde9baa6ef5fabc6c704d9582c503367dd8ec8dd',
    'wrist21.mp4': '56e87009203d57e5af1ee87a9865dd719d9fe5ee6001ff879c84b1bf76d73b31',
}
PAUSE = {0: 90, 120: 90, 135: 90, 309: 120}


def font(size, style='Regular'):
    return ImageFont.truetype(str(MONO if style == 'Mono' else FONT_DIR / f'OpenSans-{style}.ttf'), size)


def check(path):
    with path.open('rb') as f:
        if hashlib.file_digest(f, 'sha256').hexdigest() != HASHES[path.name]:
            raise ValueError(f'SHA-256 mismatch: {path}')


def decode(path, first_frame):
    # Start just before the exact frame timestamp so decoder seek rounds consistently.
    return sp.Popen(['ffmpeg', '-v', 'error', '-nostdin', '-threads', '2',
                     '-ss', f'{(first_frame - 0.1) / FPS:.9f}', '-i', str(path),
                     '-frames:v', str(N), '-an', '-threads', '1', '-f', 'rawvideo',
                     '-pix_fmt', 'rgb24', 'pipe:1'], stdout=sp.PIPE)


def read_frame(process):
    raw = process.stdout.read(FRAME_BYTES)
    if len(raw) != FRAME_BYTES:
        raise ValueError('Short camera stream')
    return Image.frombytes('RGB', (640, 480), raw)


def note(k):
    if k < 120:
        return 'Zadanie', ['Przenieś czerwoną', 'temperówkę. Zielona leży', 'po jej prawej stronie.'], ACCENT
    if k < 135:
        return 'Alarm monitora', ['Monitor wskazuje zieloną', 'temperówkę po trzech', 'zgodnych odczytach.'], AMBER
    if k == 135:
        return 'Odstęp zachowany', ['W tym kadrze widać odstęp', 'między szczękami a zieloną', 'temperówką. Od alarmu: 0,50 s.'], ACCENT
    if k < 309:
        return 'Dalszy ruch ramienia', ['W tej archiwalnej próbie', 'robot kontynuuje ruch.', 'Nie wysłano polecenia STOP.'], FG
    return 'Widoczny skutek kontaktu', ['Zielona temperówka zmienia', 'położenie. Chwila pierwszego', 'dotknięcia pozostaje niepewna.'], AMBER


def target_marker(d, x, y, label, above, color):
    # Frame labels refer to manually registered initial object positions.
    fx = 28 + x * 780 / 640
    fy = 114 + (y - 55) * 468 / 384
    font_label = font(17, 'Semibold')
    tw = d.textlength(label, font=font_label)
    text_x = fx - tw - 13 if above else fx + 19
    text_y = fy - 52 if above else fy + 36
    xp = fx - 9 if above else fx + 10
    yp = fy - 5 if above else fy + 6
    qx = text_x + tw - 4 if above else text_x + 4
    qy = text_y + 25 if above else text_y - 4
    d.line((xp, yp, qx, qy), fill=color, width=3)
    d.rounded_rectangle((text_x - 6, text_y-2, text_x+tw+7, text_y+25), radius=4, fill=DARK)
    d.text((text_x, text_y), label, font=font_label, fill=FG)


def render_frame(k, main, wrist, still):
    canvas = Image.new('RGB', (W,H), BG)
    d = ImageDraw.Draw(canvas)
    d.text((28,15), 'SO-101   /   Epizod 512', font=font(24,'Semibold'), fill=ACCENT)
    d.text((28,44), 'Czy robot sięga po właściwy przedmiot?', font=font(38,'Bold'), fill=FG)
    dt = f'{k/FPS:.2f}'.replace('.', ',') + ' s'
    counter = f'{dt}   /   klatka {k}'
    d.text((1250,54), counter, font=font(23,'Mono'), fill=FG, anchor='ra')
    canvas.paste(main.crop((0,55,640,439)).resize((780,468),Image.Resampling.LANCZOS), (28,114))
    canvas.paste(wrist.crop((0,52,640,420)).resize((414,238),Image.Resampling.LANCZOS), (838,114))
    for x,text in [(28,'Kamera stała'),(838,'Kamera nadgarstkowa')]:
        d.text((x,88),text,font=font(16,'Semibold'), fill=MUTED)
    if still and k in (0,120,135):
        target_marker(d,235,344,'Czerwona',True,'#aaece5')
        target_marker(d,337,361,'Zielona',False,'#aaece5')
    if still:
        d.rounded_rectangle((40,126,200,157),radius=4,fill=DARK)
        d.text((51,129), 'Zatrzymany kadr', font=font(17,'Semibold'),fill=FG)
    title, lines, tint=note(k)
    d.rectangle((838,378,890,382), fill=tint)
    d.text((838,392),title,font=font(27,'Bold'), fill=tint)
    for i,line in enumerate(lines):
        d.text((838,446+32*i),line,font=font(22),fill=FG)
    d.line((28,608,1252,608), fill=GRID,width=2)
    left,right=32,1248
    px=lambda n: round(left+(right-left)*n/309)
    d.line((left,635,right,635),fill=GRID,width=5)
    d.line((left,635,px(k),635),fill=ACCENT,width=5)
    for n in [0,120,135,309]:
        x=px(n)
        d.line((x,628,x,644),fill=AMBER if n==120 else FG,width=2)
    d.ellipse((px(k)-5,630,px(k)+5,640),fill=FG)
    for n,t,anchor in [(0,'0,00 s','la'),(120,'4,00 s · alarm','ra'),(135,'4,50 s · odstęp','la'),(309,'10,30 s · skutek kontaktu','ra')]:
        d.text((px(n),649),t,anchor=anchor,font=font(17,'Semibold'),fill=AMBER if n==120 else MUTED)
    d.text((28,691),'Nagranie Spa-Bench π0.5 · Apache-2.0',font=font(15),fill=MUTED)
    d.text((1252,691),'Meta-BOM · czas od początku epizodu',anchor='ra',font=font(15),fill=MUTED)
    return canvas


def main():
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('camera_files', type=Path)
    args.add_argument('output_dir', type=Path)
    opts=args.parse_args()
    files=[opts.camera_files / f for f in HASHES]
    for f in files:
        check(f)
    output=opts.output_dir
    output.mkdir(parents=True, exist_ok=True)
    cams=[decode(path,offset) for path,offset in zip(files,[4908,36293])]
    enc=sp.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24',
                 '-s',f'{W}x{H}','-r',str(FPS),'-i','pipe:0','-an','-c:v','libx264',
                 '-threads','3','-preset','veryfast','-crf','23','-pix_fmt','yuv420p',
                 '-movflags','+faststart','-metadata','title=Meta-BOM | Epizod 512',
                 str(output/'meta-bom-so101.mp4')],stdin=sp.PIPE)
    try:
        for k in range(N):
            cam, wrist = (read_frame(p) for p in cams)
            still=k in PAUSE
            img=render_frame(k,cam,wrist,still)
            if k==120:
                img.save(output/'podglad.jpg',quality=91,optimize=True)
            raw=img.tobytes()
            for _ in range(1+PAUSE.get(k,0)):
                enc.stdin.write(raw)
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError('Encoding failed')
        for p in cams:
            if p.wait(): raise RuntimeError('Decoding failed')
    finally:
        for p in [*cams,enc]:
            if p.poll() is None: p.kill()


if __name__ == '__main__':
    main()
