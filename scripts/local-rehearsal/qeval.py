#!/usr/bin/env python3
"""Read-only vm/qeval against the LOCAL rehearsal node. Usage: qeval.py <pkgpath> <expr>"""
import base64, json, os, sys, urllib.parse, urllib.request
REMOTE = os.environ.get('IMARA_LOCAL_REMOTE', 'http://127.0.0.1:26657')
assert REMOTE.startswith(('http://127.0.0.1', 'http://localhost')), 'local only'
def qeval(pkg, expr, path='vm/qeval'):
    data = (pkg + '.' + expr) if path == 'vm/qeval' else pkg
    url = REMOTE + '/abci_query?path=' + urllib.parse.quote('"' + path + '"') + '&data=0x' + data.encode().hex()
    r = json.load(urllib.request.urlopen(url))['result']['response']['ResponseBase']
    if r['Error']:
        return 'ERROR ' + json.dumps(r['Error'])[:300] + ' ' + (r.get('Log') or '')[:300]
    return base64.b64decode(r['Data'] or '').decode()
if __name__ == '__main__':
    print(qeval(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else '', sys.argv[3] if len(sys.argv) > 3 else 'vm/qeval'))
