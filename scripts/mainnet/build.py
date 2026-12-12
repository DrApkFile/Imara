#!/usr/bin/env python3
"""Generate the mainnet protocol using a closed, checked list of v2 substitutions."""
import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[2]
DEPLOYER = 'g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh'
ORACLE = f'gno.land/r/{DEPLOYER}/imara/oracle/v1'
OLD = 'gno.land/r/g1sp8hfpueqz79vydmjya3kzk5rx7pen2pu5nwt0/clarion/oracle/v3'
CHANGES = {
    'oracle.gno': [(OLD, ORACLE), ('Clarion:', 'Imara oracle:'),
        ('Clarion GNOT/USD; freshness enforced by Clarion', 'Imara oracle GNOT/USD; freshness enforced by Imara oracle')],
    'params.gno': [('OracleMinAttesters            = 3', 'OracleMinAttesters            = 2')],
    'render.gno': [('Testnet only. Unaudited.', 'Mainnet. Unaudited.'), ('quorum: 3;', 'quorum: 2;')],
    'core_test.gno': [('validClarion(100000000, 2, true)', 'validClarion(100000000, 1, true)'),
                     ('Testnet only. Unaudited.', 'Mainnet. Unaudited.')],
}


def build():
    src = ROOT/'gno/r/imara/v2'
    dst = ROOT/'gno/r/imara/mainnet'
    # This directory is generated only; source-of-truth v2 is never rewritten.
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)
    changed = []
    for name, replacements in CHANGES.items():
        path = dst/name
        text = path.read_text()
        for before, after in replacements:
            if before not in text:
                raise ValueError('v2 source changed: missing expected substitution in '+name)
            text = text.replace(before, after)
        path.write_text(text)
        changed.append(name)
    shutil.copyfile(ROOT/"scripts/mainnet/protocol_integration_test.gno", dst/"mainnet_test.gno")
    with (dst/'gnomod.toml').open('a') as stream:
        stream.write(f'\n[[replace]]\nold = "{ORACLE}"\nnew = "../oracle"\n')
    print(json.dumps({'generated':'gno/r/imara/mainnet','source':'gno/r/imara/v2',
        'changed':changed+['gnomod.toml'], 'oracle':ORACLE, 'quorum':2}))

if __name__ == '__main__':
    build()
