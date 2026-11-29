"""Repeat the released 97-scenario campaign as an independent control on new inputs."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse
import subprocess
import sys
import tempfile

BASE = Path(__file__).resolve().parent.parent
OLD_SEED = 'MB2-20261129-A'
CONTROL_SEED = 'MB200-20261129-B-INTEGRATION'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    families = ('shop', 'booking', 'm7', 'robot')
    with tempfile.TemporaryDirectory(dir=BASE, prefix='kontrola-') as folder:
        scripts = Path(folder)
        for name in families:
            source = (BASE / 'proby-2m' / (name + '.py')).read_text()
            if source.count(OLD_SEED) != 1:
                raise ValueError(f'Unexpected generator source: {name}')
            (scripts / (name + '.py')).write_text(source.replace(OLD_SEED, CONTROL_SEED))
        def execute(name):
            with (output / (name + '.log')).open('w') as log:
                subprocess.run([sys.executable, scripts / (name + '.py'), output / (name + '.csv.gz'),
                                '--workers', '2' if name == 'booking' else '1'],
                               stdout=log, stderr=subprocess.STDOUT, check=True)
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(execute, families))
    subprocess.run([sys.executable, BASE / 'proby-2m/audyt.py', output,
                    '--output', output / 'wyniki.json'], check=True)


if __name__ == '__main__':
    main()
