#!/usr/bin/env python3
"""Copy a package directory into a deploy staging directory without [[replace]].

gnomod.toml [[replace]] blocks exist only so local `gno test` resolves the
oracle from ../oracle. The chain refuses any package that still has one
("development packages are not allowed", gno v1.8.1 keeper checkGnomodConstraints),
on both the normal and the inert submission path. Measured on a local v1.8.1
node: evidence/local-rehearsal/. Only gnomod.toml changes; every other file is
copied byte for byte, and the digests of the staged files are printed.

Usage: stage-deploy.py <pkgdir> <staging-dir>
"""
import hashlib, json, re, shutil, sys
from pathlib import Path

REPLACE_BLOCK = re.compile(r'\n*\[\[replace\]\]\nold = "[^"\n]+"\nnew = "[^"\n]+"\n?')


def strip_replace(text):
    stripped = REPLACE_BLOCK.sub('\n', text).rstrip('\n') + '\n'
    if 'replace' in stripped:
        raise ValueError('unrecognised replace directive left in gnomod.toml')
    return stripped


def stage(src, dst):
    src, dst = Path(src), Path(dst)
    if not (src/'gnomod.toml').is_file():
        raise SystemExit(f'{src} has no gnomod.toml')
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)
    gnomod = dst/'gnomod.toml'
    gnomod.write_text(strip_replace(gnomod.read_text()))
    digests = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(dst.iterdir()) if p.is_file()}
    return {'source': str(src), 'staged': str(dst), 'files': len(digests), 'sha256': digests}


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    print(json.dumps(stage(sys.argv[1], sys.argv[2]), indent=1))
