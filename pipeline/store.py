"""Keeps every version of every official file, untouched. Nothing is ever overwritten.

data/snapshots/<source>/<part>/<hash>.gz   the exact bytes we were sent
data/snapshots/manifest.jsonl              one line per check: what was asked, when, and whether the numbers changed
"""
import gzip, hashlib, json, os
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(os.environ.get('IMPORT_GAP_DATA', Path(__file__).resolve().parent.parent / 'data')) / 'snapshots'


def now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def manifest():
    path = ROOT / 'manifest.jsonl'
    return [json.loads(x) for x in path.read_text('utf8').splitlines()] if path.exists() else []


def note(**line):
    ROOT.mkdir(parents=True, exist_ok=True)
    with open(ROOT / 'manifest.jsonl', 'a', encoding='utf8') as f:
        f.write(json.dumps({'at': now(), **line}, ensure_ascii=False) + '\n')


def fingerprint(rows):
    """Same numbers give the same fingerprint, whatever order or time stamp the site adds."""
    h = hashlib.sha256()
    for r in sorted('\t'.join(map(str, r)) for r in rows):
        h.update(r.encode() + b'\n')
    return h.hexdigest()[:16]


def last_good(source, part, lines=None):
    ok = [m for m in (manifest() if lines is None else lines)
          if m['source'] == source and m['part'] == part and m['status'] in ('new', 'same')]
    return ok[-1] if ok else None


def path_of(source, part, mark):
    return ROOT / source / part / f'{mark}.gz'


def keep(source, part, raw, mark):
    p = path_of(source, part, mark)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix('.tmp')
    tmp.write_bytes(gzip.compress(raw, mtime=0))
    tmp.replace(p)


def read(source, part, mark):
    return gzip.decompress(path_of(source, part, mark).read_bytes())
