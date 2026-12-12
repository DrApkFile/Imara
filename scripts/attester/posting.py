"""Pure per-signer heartbeat/deviation decisions; no key access or networking."""
from dataclasses import dataclass
from decimal import Decimal
import json
import re

HEARTBEAT_BLOCKS = 450
MOVE_BPS = 50
MAX_AGE_BLOCKS = 900

@dataclass(frozen=True)
class Sample:
    price: int
    height: int
    stake: int

def parse_submissions(text):
    match = re.fullmatch(r'\(("(?:[^"\\]|\\.)*")? string\)\s*\((true|false) bool\)', text.strip())
    if not match:
        raise ValueError('unrecognised Clarion GetSubmissions response')
    raw = json.loads(match[1]) if match[1] is not None else ''
    if not raw:
        return {}
    if match[2] != 'true':
        raise ValueError('Clarion returned submissions for an unavailable feed')
    samples = {}
    for entry in raw.split(','):
        item = re.fullmatch(r'(g1[023456789acdefghjklmnpqrstuvwxyz]{38})=(\d+)@(\d+)#(\d+)', entry)
        if not item or item[1] in samples or any(int(item[i]) <= 0 for i in (2, 3, 4)):
            raise ValueError('invalid or duplicate Clarion sample')
        samples[item[1]] = Sample(*(int(item[i]) for i in (2, 3, 4)))
    return samples

def posting_plan(keys, fixed, height, samples):
    if not isinstance(height, int) or isinstance(height, bool) or height <= 0:
        raise ValueError('invalid Onyx height for posting decision')
    if not isinstance(fixed, int) or isinstance(fixed, bool) or fixed <= 0:
        raise ValueError('invalid fresh market price for posting decision')
    decisions = {}
    for name, address in keys:
        sample = samples.get(address)
        entry = {'key': name, 'address': address, 'market_price': fixed,
                 'observed_height': height, 'sample_price': None, 'sample_height': None,
                 'age_blocks': None, 'move_bps': None, 'decision': 'post', 'reason': 'no_sample'}
        if sample:
            age = height - sample.height
            if age < 0:
                raise ValueError(name + ': on-chain sample is ahead of the observed height')
            delta = abs(fixed - sample.price)
            entry.update(sample_price=sample.price, sample_height=sample.height, age_blocks=age,
                         move_bps=str(Decimal(delta) * 10000 / Decimal(sample.price)))
            if age >= HEARTBEAT_BLOCKS:
                entry['reason'] = 'heartbeat'
            elif delta * 10000 >= sample.price * MOVE_BPS:
                entry['reason'] = 'market_move'
            else:
                entry.update(decision='skip', reason='fresh_unchanged')
        decisions[name] = entry
    return decisions
