"""Imara stress tests: replay real GNOT prices against Imara's mainnet parameters.

Parameters come from gno/r/imara/mainnet/params.gno (commit 46a939c):
MCR 150%, liquidator bonus 0.5% of collateral, liquidation reserve 0.5 IMD,
min net debt 2 IMD. Liquidation order, Stability Pool offset and redistribution
follow liquidate.gno / redistribute.gno. No recovery mode exists in the code.

Trove books are hypothetical (mainnet holds zero troves today); they are seeded and
deterministic so every number in the paper can be re-run.
"""
import csv, json, math, random, sys, os

MCR = 1.50
BONUS = 0.005
RESERVE = 0.5
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, '..', 'data')

def load_daily():
    rows = list(csv.DictReader(open(os.path.join(DATA, 'gnot_daily_kraken.csv'))))
    return [{k: (v if k == 'date' else float(v)) for k, v in r.items()} for r in rows]

def load_hourly():
    rows = list(csv.DictReader(open(os.path.join(DATA, 'gnot_hourly_kraken_dec23_26.csv'))))
    return [{k: (v if k == 'utc' else float(v)) for k, v in r.items()} for r in rows]

def make_book(kind, n=500, total_debt=100_000.0, price=0.0372, seed=7):
    """Collateral ratios: tight = uniform 150-200%; typical = 150% + Exp(mean 100pp);
    cautious = 150% + Exp(mean 200pp). Debt per trove: lognormal, scaled to total_debt.
    Each trove's debt includes the 0.5 IMD liquidation reserve; minimum net debt 2 IMD."""
    rng = random.Random(seed)
    debts = [math.exp(rng.gauss(0, 1.0)) for _ in range(n)]
    s = sum(debts)
    debts = [max(2.0 + RESERVE, d / s * total_debt) for d in debts]
    troves = []
    for d in debts:
        if kind == 'tight':
            cr = rng.uniform(1.50, 2.00)
        elif kind == 'typical':
            cr = 1.50 + rng.expovariate(1 / 1.0)
        elif kind == 'cautious':
            cr = 1.50 + rng.expovariate(1 / 2.0)
        else:
            raise ValueError(kind)
        cr = max(cr, 1.5001)
        troves.append({'debt': d, 'coll': d * cr / price})
    return troves

class System:
    def __init__(self, troves, sp_share):
        self.t = [dict(x) for x in troves]
        self.debt0 = sum(x['debt'] for x in self.t)
        self.sp = sp_share * self.debt0
        self.sp0 = self.sp
        self.sp_coll = 0.0
        self.liquidated = 0
        self.short = 0           # liquidated loans whose collateral (after bonus) was worth less than their debt
        self.shortfall = 0.0     # USD gap on those loans, at the liquidation price
        self.redistributed = 0.0
        self.bonus_gnot = 0.0
        self.sp_loss_usd = 0.0

    def active(self):
        return [x for x in self.t if x['debt'] > 0]

    def liquidate(self, oracle):
        while True:
            act = self.active()
            below = [x for x in act if x['coll'] * oracle / x['debt'] < MCR]
            if not below:
                return
            x = min(below, key=lambda y: y['coll'] / y['debt'])
            if self.sp < x['debt'] and len(act) == 1:
                return  # liquidate.gno: last trove cannot be liquidated without full SP cover
            coll, debt = x['coll'], x['debt']
            bonus = coll * BONUS
            net_value = (coll - bonus) * oracle
            if net_value < debt:
                self.short += 1
                self.shortfall += debt - net_value
            offset = min(debt, self.sp)
            sp_coll = (coll - bonus) * offset / debt
            self.sp -= offset
            self.sp_coll += sp_coll
            if offset > 0:
                self.sp_loss_usd += max(0.0, offset - sp_coll * oracle)
            red_coll = coll - bonus - sp_coll
            red_debt = debt - offset
            x['debt'] = 0.0; x['coll'] = 0.0
            self.liquidated += 1
            self.bonus_gnot += bonus
            if red_debt > 0:
                rest = self.active()
                stake = sum(y['coll'] for y in rest)
                for y in rest:
                    w = y['coll'] / stake
                    y['coll'] += red_coll * w
                    y['debt'] += red_debt * w
                self.redistributed += red_debt

    def report(self, market):
        act = self.active()
        debt = sum(x['debt'] for x in act)
        coll = sum(x['coll'] for x in act)
        under = [x for x in act if x['coll'] * market < x['debt']]
        bad = sum(x['debt'] - x['coll'] * market for x in under)
        return {
            'troves_liquidated_pct': round(100 * self.liquidated / len(self.t), 1),
            'debt_remaining_pct': round(100 * debt / self.debt0, 1),
            'loans_ended_short': self.short,
            'shortfall_usd_per_100k': round(self.shortfall * 100_000 / self.debt0, 0),
            'sp_used_pct': round(100 * (self.sp0 - self.sp) / self.sp0, 1) if self.sp0 else None,
            'sp_loss_usd_per_100k': round(self.sp_loss_usd * 100_000 / self.debt0, 0),
            'redistributed_pct_of_debt': round(100 * self.redistributed / self.debt0, 1),
            'remaining_underwater_troves': len(under),
            'bad_debt_usd_per_100k': round(bad * 100_000 / self.debt0, 0),
            'tcr_pct': round(100 * coll * market / debt, 1) if debt else None,
            'redemptions_blocked': bool(debt and coll * market / debt < MCR),
        }

def gap_shock(kind, sp_share, drop):
    """Price falls by `drop` with no chance to liquidate in between (gap, or feed frozen),
    then liquidations run at the new price."""
    p0 = 0.0372
    s = System(make_book(kind, price=p0), sp_share)
    p1 = p0 * (1 - drop)
    s.liquidate(p1)
    return s.report(p1)

def replay(kind, sp_share, oracle_path, market_path):
    s = System(make_book(kind, price=oracle_path[0]), sp_share)
    worst = None
    for o, m in zip(oracle_path, market_path):
        if o is not None:
            s.liquidate(o)
        r = s.report(m)
        if worst is None or r['bad_debt_usd_per_100k'] > worst['bad_debt_usd_per_100k']:
            worst = r
    return s.report(market_path[-1]), worst

def main():
    out = {}
    daily = load_daily(); hourly = load_hourly()
    # 1. data facts
    closes = [d['close'] for d in daily]
    day_open_low = sorted(((d['low'] / d['open'] - 1, d['date']) for d in daily[1:]))[:5]
    cc = sorted(((daily[i]['close'] / daily[i-1]['close'] - 1, daily[i]['date']) for i in range(1, len(daily))))[:5]
    def worst_window(k):
        best = (0, None)
        for i in range(len(daily) - k):
            lo = min(d['low'] for d in daily[i+1:i+1+k])
            r = lo / daily[i]['close'] - 1
            if r < best[0]:
                best = (r, daily[i]['date'])
        return best
    hourly_cc = sorted(((hourly[i]['close'] / hourly[i-1]['close'] - 1, hourly[i]['utc']) for i in range(1, len(hourly))))[:3]
    hourly_wick = sorted(((hourly[i]['low'] / hourly[i-1]['close'] - 1, hourly[i]['utc']) for i in range(1, len(hourly))))[:3]
    rets = [math.log(closes[i] / closes[i-1]) for i in range(2, len(closes))]  # skip listing day
    mu = sum(rets) / len(rets)
    vol = math.sqrt(sum((r - mu) ** 2 for r in rets) / (len(rets) - 1))
    out['data'] = {
        'days': len(daily), 'first': daily[0]['date'], 'last': daily[-1]['date'],
        'peak_close': max((d['close'], d['date']) for d in daily),
        'peak_high': max((d['high'], d['date']) for d in daily),
        'trough_low': min((d['low'], d['date']) for d in daily),
        'worst_day_open_to_low': day_open_low,
        'worst_close_to_close': cc,
        'worst_window_close_to_low': {k: worst_window(k) for k in (1, 3, 7, 14, 30)},
        'worst_hourly_close_to_close': hourly_cc,
        'worst_hourly_prevclose_to_low': hourly_wick,
        'daily_vol_ex_listing_pct': round(100 * vol, 2),
        'annualised_vol_pct': round(100 * vol * math.sqrt(365), 1),
    }
    # 2. gap shocks
    gaps = {}
    for kind in ('tight', 'typical', 'cautious'):
        for sp in (0.0, 0.25, 0.5):
            for drop in (0.10, 0.20, 0.30, 0.333, 0.40, 0.50, 0.60):
                gaps[f'{kind}|sp{int(sp*100)}|drop{int(round(drop*100))}'] = gap_shock(kind, sp, drop)
    out['gap_shocks'] = gaps
    # 3. Dec 24 replay, hourly. Oracle = hourly close (attesters post every 20 min from a
    # 3-source median, so they see roughly the close, not a one-exchange wick). Market check
    # uses the hourly low (worst case for anyone holding collateral at that minute).
    h = hourly
    start = next(i for i, r in enumerate(h) if r['utc'] == '2026-12-24 00:00')
    seg = h[start - 1:]
    oracle = [r['close'] for r in seg]
    market_low = [r['low'] for r in seg]
    rep = {}
    for kind in ('tight', 'typical', 'cautious'):
        for sp in (0.0, 0.5):
            end, worst = replay(kind, sp, oracle, market_low)
            rep[f'{kind}|sp{int(sp*100)}|live_oracle'] = {'end': end, 'worst_hour': worst}
            # feed frozen from 19:00 to 23:00 (sources split >3% or bot down), resumes at 23:00 close
            frozen = [o if not ('2026-12-24 19:00' <= r['utc'] <= '2026-12-24 22:00') else None for o, r in zip(oracle, seg)]
            end, worst = replay(kind, sp, frozen, market_low)
            rep[f'{kind}|sp{int(sp*100)}|frozen_19_to_23'] = {'end': end, 'worst_hour': worst}
            # oracle printing the Kraken wick (worst case: a source reports the low)
            end, worst = replay(kind, sp, market_low, market_low)
            rep[f'{kind}|sp{int(sp*100)}|oracle_sees_wick'] = {'end': end, 'worst_hour': worst}
    out['dec24_replay'] = rep
    # 4. full-history daily replay from the Sep 23 peak, oracle = daily close (conservative:
    # real attesters post 72 times a day), market = daily low.
    i0 = next(i for i, d in enumerate(daily) if d['date'] == '2026-09-23')
    seg = daily[i0:]
    full = {}
    for kind in ('tight', 'typical', 'cautious'):
        for sp in (0.0, 0.5):
            end, worst = replay(kind, sp, [d['close'] for d in seg], [d['low'] for d in seg])
            full[f'{kind}|sp{int(sp*100)}'] = {'end': end, 'worst_day': worst}
    out['history_replay_from_sep23'] = full
    # 5. "feed off" scenario actually lived: posting stopped; suppose troves were opened at the
    # Dec 21 close and the feed was off until the Dec 25 00:00 hour.
    p_open = next(d['close'] for d in daily if d['date'] == '2026-12-21')
    p_resume = next(r['close'] for r in hourly if r['utc'] == '2026-12-25 00:00')
    p_worst = min(r['low'] for r in hourly if r['utc'] < '2026-12-25 00:00')
    feed = {}
    for kind in ('tight', 'typical', 'cautious'):
        for sp in (0.0, 0.5):
            s = System(make_book(kind, price=p_open), sp)
            s.liquidate(p_resume)
            feed[f'{kind}|sp{int(sp*100)}'] = s.report(p_resume)
    out['feed_off_dec21_to_dec25'] = {'open_price': p_open, 'resume_price': p_resume,
                                      'drop_pct': round(100 * (p_resume / p_open - 1), 1),
                                      'worst_low_while_off': p_worst, 'results': feed}
    # 6. which CR survives which gap: underwater threshold
    out['cr_needed_to_survive_gap'] = {f'{int(d*100)}%': round(100 / (1 - d), 1) for d in (0.2, 0.3, 0.333, 0.35, 0.4, 0.5, 0.6)}
    json.dump(out, open(os.path.join(HERE, 'results.json'), 'w'), indent=1)
    print(json.dumps(out['data'], indent=1))

if __name__ == '__main__':
    main()
