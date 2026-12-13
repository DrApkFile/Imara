#!/usr/bin/env python3
"""Verify this recovery's exact Demo calls and native funding transfers on Onyx."""
import base64
import hashlib
import json
from pathlib import Path

from receipts import read_block, fetch, fields, coin_amount, receipt_for_hash

OUT = Path('evidence/feed-recovery-20261213')
OWNER = 'g1t8yrksdm32y64qltyfsccj4xxw53dm7elmvwdh'

def native(record, source):
    height = record['height']; block = read_block(height, source)
    transactions = block['result']['block']['data']['txs']
    matches = [(i, base64.b64decode(raw)) for i, raw in enumerate(transactions)
               if base64.b64encode(hashlib.sha256(base64.b64decode(raw)).digest()).decode() == record['tx_hash']]
    if len(matches) != 1: raise ValueError('Funding hash not found exactly once')
    index, raw = matches[0];tx = fields(raw)
    if len(tx[1]) != 1: raise ValueError('Funding has multiple messages')
    message = fields(tx[1][0]);call = fields(message[2][0])
    if message[1] != [b'/bank.MsgSend'] or call[1] != [OWNER.encode()] or call[2] != [record['recipient'].encode()] or call[3] != [(str(record['amount_ugnot'])+'ugnot').encode()]:
        raise ValueError('Funding transaction differs from reviewed recipient/amount')
    fee = fields(tx[2][0])
    if fee[1] != [40000000] or fee[2] != [b'25000ugnot']: raise ValueError('Funding gas/fee differs')
    results = fetch('https://gnoland-testnet-rpc.itrocket.net/block_results?height='+str(height))
    (source/(str(height)+'-results.json')).write_text(json.dumps(results, indent=2)+'\n')
    result = results['result']['results']['deliver_tx'][index]
    if result['ResponseBase'].get('Error'): raise ValueError('Funding transaction failed')
    storage = sum(coin_amount(event.get('fee_delta'))-coin_amount(event.get('fee_refund')) for event in result['ResponseBase'].get('Events') or [])
    if storage != 0: raise ValueError('Unexpected storage charge on native funding')
    return {'hash': record['tx_hash'], 'height': height, 'success': True,
            'from': OWNER, 'to': record['recipient'], 'amount_ugnot': record['amount_ugnot'],
            'gas_used': int(result['GasUsed']), 'gas_fee_ugnot': 25000, 'storage_fee_ugnot': 0,
            'verified': 'exact block bytes/hash + bank MsgSend sender/recipient/amount + successful result + gas + zero storage'}

def main():
    source = OUT/'operation-sources';source.mkdir(exist_ok=True)
    records = []
    for path in sorted(OUT.glob('demo-2026*.json')):
        record = json.loads(path.read_text())
        receipt = receipt_for_hash(record['tx_hash'], source, known_height=record.get('tx_height'))
        if receipt is None or not receipt['success'] or receipt['caller'] != OWNER or receipt['func'] != 'SetDemoPrice' or receipt['args'] != ['100000000']:
            raise ValueError('Demo refresh not confirmed exactly')
        records.append(receipt)
    for path in sorted(OUT.glob('topup-[123].json')):
        records.append(native(json.loads(path.read_text()), source))
    (OUT/'verified-recovery-operations.json').write_text(json.dumps(records, indent=2)+'\n')
    print(json.dumps(records, indent=2))

if __name__ == '__main__': main()
