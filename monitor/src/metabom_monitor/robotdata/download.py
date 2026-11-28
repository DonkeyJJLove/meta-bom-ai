"""Download the pinned physical evaluation sources and check their SHA256."""
import argparse
import hashlib
from pathlib import Path
import shutil
import urllib.request

ROOT = 'https://huggingface.co/datasets/Spa-Bench/spa-bench-eval-rollouts-pi-0-5-full/resolve/b04f54b130ea84f25ab711b6dece329b3eaa8245/'
FILES = {
    'middle26.mp4': 'videos/observation.images.middle/chunk-000/file-026.mp4',
    'middle27.mp4': 'videos/observation.images.middle/chunk-000/file-027.mp4',
    'wrist21.mp4': 'videos/observation.images.wrist/chunk-000/file-021.mp4',
    'wrist22.mp4': 'videos/observation.images.wrist/chunk-000/file-022.mp4',
    'data19.parquet': 'data/chunk-000/file-019.parquet',
    'ep.parquet': 'meta/episodes/chunk-000/file-000.parquet',
}

def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('directory',type=Path); args=parser.parse_args()
    args.directory.mkdir(exist_ok=True,parents=True)
    sums={name:digest for digest,name in (line.split() for line in Path(__file__).with_name('source.sha256').read_text().splitlines())}
    for name,source in FILES.items():
        path=args.directory/name
        if path.is_file() and sha(path)==sums[name]:
            continue
        partial=path.with_name(name+'.part')
        with urllib.request.urlopen(ROOT+source,timeout=160) as r, partial.open('wb') as f:
            shutil.copyfileobj(r,f)
        if sha(partial)!=sums[name]:
            raise ValueError(f'Source mismatch: {name}')
        partial.replace(path)
if __name__=='__main__':
    main()
