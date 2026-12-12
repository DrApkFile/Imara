#!/usr/bin/env python3
"""Build the same oracle/protocol with distinct testnet-only signer identities and paths."""
import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[2]
owner = 'g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh'
base = f'gno.land/r/{owner}/imara'
source_oracle = f'{base}/oracle/v1'
rehearsal_oracle = f'{base}/rehearsal/oracle/v1'
rehearsal_protocol = f'{base}/rehearsal/protocol/v1'
mainnet_keys = json.loads((Path.home()/'.config/imara-mainnet/attesters.json').read_text())
testnet_keys = json.loads((Path.home()/'.config/imara-rehearsal/attesters.json').read_text())
if len({entry['address'] for entry in mainnet_keys+testnet_keys}) != 6:
    raise ValueError('mainnet and rehearsal signers must be distinct')
destination = ROOT/'gno/r/imara/rehearsal'
if destination.exists(): shutil.rmtree(destination)
for source_name, target_name, path in [('oracle','oracle',rehearsal_oracle),('mainnet','protocol',rehearsal_protocol)]:
    target = destination/target_name
    shutil.copytree(ROOT/'gno/r/imara'/source_name, target)
    for file in target.glob('*.gno'):
        text = file.read_text()
        if target_name == 'protocol': text = text.replace('package imara','package protocol')
        text = text.replace(source_oracle,rehearsal_oracle).replace('Mainnet. Unaudited.','Onyx rehearsal. Unaudited.')
        for live, test in zip(mainnet_keys,testnet_keys): text = text.replace(live['address'],test['address'])
        file.write_text(text)
    module = f'module = "{path}"\ngno = "0.9"\n'
    if target_name == 'protocol': module += f'\n[[replace]]\nold = "{rehearsal_oracle}"\nnew = "../oracle"\n'
    (target/'gnomod.toml').write_text(module)
print(json.dumps({'oracle':rehearsal_oracle,'protocol':rehearsal_protocol,'keys':testnet_keys}))
