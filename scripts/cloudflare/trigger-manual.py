#!/usr/bin/env python3
"""Invoke this Worker's protected endpoint; the GitHub PAT stays inside Cloudflare."""
import argparse
from pathlib import Path
import urllib.request
from urllib.parse import urlparse

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('url', help='exact workers.dev URL printed by this Worker deployment')
args = parser.parse_args()
url = urlparse(args.url)
if url.scheme != 'https' or not url.hostname or not url.hostname.startswith('imara-attester-trigger.') or not url.hostname.endswith('.workers.dev') or url.path not in ('', '/') or url.query or url.fragment or url.username:
    raise SystemExit('Expected the dedicated imara-attester-trigger workers.dev URL')
path = Path.home()/'.config/imara-attester-trigger/manual.token'
if path.is_symlink() or path.stat().st_mode & 0o077:
    raise SystemExit('Manual invocation token must be a private regular file')
request = urllib.request.Request(args.url.rstrip('/')+'/trigger', data=b'',
    headers={'Authorization':'Bearer '+path.read_text().strip(),'User-Agent':'imara-attester-trigger-operator/1.0'}, method='POST')
with urllib.request.urlopen(request,timeout=30) as response:
    print('Worker manual invocation HTTP '+str(response.status))
    if response.status != 204:raise SystemExit('Expected GitHub dispatch HTTP204; inspect Worker logs')
