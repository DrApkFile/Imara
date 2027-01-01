#!/usr/bin/env python3
"""Post the due GNOT/USD samples to Imara oracle/v2 on Onyx testnet, once, then remove the keys.

Runs from the `oracle-v2` job of .github/workflows/attester.yml, inside the Onyx
window in schedule.py. Each post is `Submit` on oracle/v2 and nothing else, with
onyx_v2_plan's caps, simulated by gnokey before it is sent, at most once per key
per run and never retried: an unknown outcome is settled by the next run's read.
"""
import argparse
import os
from pathlib import Path
import signal
import sys

import mainnet_post
import onyx_v2_plan
import schedule
from run_ci import redact

def execute(gnokey, workdir, mnemonics, **kwargs):
    return mainnet_post.execute(gnokey, workdir, mnemonics, target=onyx_v2_plan,
                                window=schedule.require_window, **kwargs)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--gnokey', default='gnokey')
    parser.add_argument('--workdir', type=Path, required=True)
    args = parser.parse_args()
    mnemonics = [os.environ.pop(name, '').strip() for name in onyx_v2_plan.SECRET_NAMES]
    def interrupted(signum, frame):
        raise SystemExit(128 + signum)
    signal.signal(signal.SIGTERM, interrupted)
    try:
        return execute(args.gnokey, args.workdir, mnemonics)
    except Exception as error:
        print(redact('Onyx oracle/v2 run failed: ' + str(error), mnemonics), file=sys.stderr)
        return 1

if __name__ == '__main__':
    sys.exit(main())
