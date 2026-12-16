#!/usr/bin/env python3
"""Print one SHA-256 for the files gnokey uploads from a package directory.

Usage: tree-digest.py <pkgdir> [<pkgdir> ...]
Covers *.gno and gnomod.toml, sorted by name; the digest is over
"<name>\\0<sha256 of file>\\n" lines. Compare with briefing/MAINNET_LAUNCH.md
before each addpkg. Read-only.
"""
import hashlib
import sys
from pathlib import Path


def digest(pkgdir):
    root = Path(pkgdir)
    files = sorted(p for p in root.iterdir() if p.is_file() and (p.suffix == '.gno' or p.name == 'gnomod.toml'))
    if not files:
        raise SystemExit('no package files in ' + pkgdir)
    h = hashlib.sha256()
    for p in files:
        h.update(p.name.encode() + b'\0' + hashlib.sha256(p.read_bytes()).hexdigest().encode() + b'\n')
    return h.hexdigest(), len(files)


if __name__ == '__main__':
    for d in sys.argv[1:] or sys.exit(__doc__):
        value, count = digest(d)
        print(f'{value}  {count} files  {d}')
