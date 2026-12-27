"""Static SVG charts for the whitepaper. Single axis, validated palette slots 1-3
(#257de0 blue, #f47230 orange, #00b894 aqua; dataviz reference palette), text in ink tokens."""
import csv, json, os
HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, '..', 'data'); OUT = os.path.join(HERE, '..', 'charts')
INK, MUTED, GRID, SURF = '#263d35', '#6f786e', '#e3e3d8', '#fffefa'
S1, S2, S3 = '#257de0', '#f47230', '#00b894'
FONT = 'font-family="DM Sans, system-ui, sans-serif"'

def frame(w, h, title, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="{title}" {FONT}>'
            f'<rect width="{w}" height="{h}" fill="{SURF}" rx="10"/>{body}</svg>')

def axis_y(x0, x1, y_of, ticks, fmt):
    s = ''
    for t in ticks:
        y = y_of(t)
        s += f'<line x1="{x0}" x2="{x1}" y1="{y:.1f}" y2="{y:.1f}" stroke="{GRID}" stroke-width="1"/>'
        s += f'<text x="{x0-8}" y="{y+4:.1f}" font-size="12" fill="{MUTED}" text-anchor="end">{fmt(t)}</text>'
    return s

def price_chart():
    rows = list(csv.DictReader(open(os.path.join(D, 'gnot_daily_kraken.csv'))))
    W, H, L, R, T, B = 760, 340, 64, 24, 48, 44
    n = len(rows); ymax = 0.14
    x = lambda i: L + i * (W - L - R) / (n - 1)
    y = lambda v: T + (1 - v / ymax) * (H - T - B)
    body = f'<text x="{L}" y="26" font-size="15" font-weight="700" fill="{INK}">GNOT price, daily, Kraken GNOT/USD (Sep 16 to Dec 27, 2026)</text>'
    body += axis_y(L, W - R, y, [0, 0.02, 0.04, 0.06, 0.08, 0.10, 0.12, 0.14], lambda t: f'${t:.2f}')
    band = ' '.join(f'{x(i):.1f},{y(float(r["high"])):.1f}' for i, r in enumerate(rows))
    band += ' ' + ' '.join(f'{x(i):.1f},{y(float(r["low"])):.1f}' for i, r in reversed(list(enumerate(rows))))
    body += f'<polygon points="{band}" fill="{S1}" fill-opacity="0.14"/>'
    line = ' '.join(f'{x(i):.1f},{y(float(r["close"])):.1f}' for i, r in enumerate(rows))
    body += f'<polyline points="{line}" fill="none" stroke="{S1}" stroke-width="2" stroke-linejoin="round"/>'
    for i, r in enumerate(rows):
        body += (f'<rect x="{x(i)-3.5:.1f}" y="{T}" width="7" height="{H-T-B}" fill="transparent">'
                 f'<title>{r["date"]}: close ${float(r["close"]):.4f}, low ${float(r["low"]):.4f}, high ${float(r["high"]):.4f}</title></rect>')
    for i, r in enumerate(rows):
        if r['date'] in ('2026-09-16', '2026-10-15', '2026-11-15', '2026-12-16'):
            body += f'<text x="{x(i):.1f}" y="{H-B+20}" font-size="12" fill="{MUTED}" text-anchor="middle">{r["date"][5:]}</text>'
    i24 = next(i for i, r in enumerate(rows) if r['date'] == '2026-12-24')
    body += f'<line x1="{x(i24):.1f}" x2="{x(i24):.1f}" y1="{y(0.0189)+4:.1f}" y2="{y(0.075):.1f}" stroke="{INK}" stroke-width="1" stroke-dasharray="3 3"/>'
    body += f'<text x="{x(i24)-6:.1f}" y="{y(0.079):.1f}" font-size="12" fill="{INK}" text-anchor="end">Dec 24: -43% open to low (wugnot exploit sale)</text>'
    body += f'<text x="{x(7)+6:.1f}" y="{y(0.1333)+4:.1f}" font-size="12" fill="{INK}">Sep 23 high $0.1333</text>'
    body += f'<text x="{L}" y="{H-8}" font-size="11" fill="{MUTED}">Line: daily close. Band: daily low to high. Source: Kraken public OHLC API.</text>'
    open(os.path.join(OUT, 'gnot-price.svg'), 'w').write(frame(W, H, 'GNOT daily price, Kraken', body))

def dec24_chart():
    rows = list(csv.DictReader(open(os.path.join(D, 'gnot_hourly_kraken_dec23_26.csv'))))
    rows = [r for r in rows if '2026-12-24 12:00' <= r['utc'] <= '2026-12-25 12:00']
    W, H, L, R, T, B = 760, 320, 64, 24, 48, 44
    n = len(rows); ymin, ymax = 0.015, 0.036
    x = lambda i: L + i * (W - L - R) / (n - 1)
    y = lambda v: T + (1 - (v - ymin) / (ymax - ymin)) * (H - T - B)
    body = f'<text x="{L}" y="26" font-size="15" font-weight="700" fill="{INK}">The Dec 24 crash hour by hour (UTC), Kraken GNOT/USD</text>'
    body += axis_y(L, W - R, y, [0.015, 0.020, 0.025, 0.030, 0.035], lambda t: f'${t:.3f}')
    for i, r in enumerate(rows):
        lo, hi = float(r['low']), float(r['high'])
        body += f'<line x1="{x(i):.1f}" x2="{x(i):.1f}" y1="{y(hi):.1f}" y2="{y(lo):.1f}" stroke="{S1}" stroke-opacity="0.45" stroke-width="3" stroke-linecap="round"><title>{r["utc"]}: low ${lo:.5f}, high ${hi:.5f}, close ${float(r["close"]):.5f}</title></line>'
    line = ' '.join(f'{x(i):.1f},{y(float(r["close"])):.1f}' for i, r in enumerate(rows))
    body += f'<polyline points="{line}" fill="none" stroke="{S1}" stroke-width="2"/>'
    pre = 0.02907
    body += f'<line x1="{L}" x2="{W-R}" y1="{y(pre*2/3):.1f}" y2="{y(pre*2/3):.1f}" stroke="{S2}" stroke-width="2" stroke-dasharray="6 4"/>'
    body += f'<text x="{L+6}" y="{y(pre*2/3)+16:.1f}" font-size="12" fill="{INK}">Dashed: one-third below the 19:00 close, where a loan at exactly 150% is worth its debt</text>'
    for i, r in enumerate(rows):
        if r['utc'][11:] in ('18:00', '00:00', '06:00') or i == 0:
            anchor = 'start' if i == 0 else 'middle'
            body += f'<text x="{x(i):.1f}" y="{H-B+20}" font-size="12" fill="{MUTED}" text-anchor="{anchor}">{r["utc"][5:16]}</text>'
    i20 = next(i for i, r in enumerate(rows) if r['utc'] == '2026-12-24 20:00')
    body += f'<text x="{x(i20)+10:.1f}" y="{y(0.0255):.1f}" font-size="12" fill="{INK}">20:00 hour: low $0.01895,</text><text x="{x(i20)+10:.1f}" y="{y(0.0255)+15:.1f}" font-size="12" fill="{INK}">-34.8% from the 19:00 close</text>'
    body += f'<text x="{L}" y="{H-8}" font-size="11" fill="{MUTED}">Line: hourly close. Bars: hourly low to high. The attacker sold about 1.19M GNOT on MEXC from 20:17 to 21:28 UTC.</text>'
    open(os.path.join(OUT, 'dec24-hourly.svg'), 'w').write(frame(W, H, 'GNOT hourly price on Dec 24', body))

def gap_chart():
    r = json.load(open(os.path.join(HERE, 'results.json')))['gap_shocks']
    drops = [10, 20, 30, 33, 40, 50, 60]
    W, H, L, R, T, B = 760, 360, 64, 120, 48, 66
    x = lambda d: L + (d - 10) / 50 * (W - L - R)
    y = lambda v: T + (1 - v / 100) * (H - T - B)
    body = f'<text x="{L}" y="26" font-size="15" font-weight="700" fill="{INK}">Share of loans that end short after a sudden GNOT drop (Stability Pool = 50% of debt)</text>'
    body += axis_y(L, W - R, y, [0, 20, 40, 60, 80, 100], lambda t: f'{t}%')
    for d in drops:
        if d != 33:
            body += f'<text x="{x(d):.1f}" y="{H-B+20}" font-size="12" fill="{MUTED}" text-anchor="middle">-{d}%</text>'
    body += f'<text x="{(L+W-R)/2:.0f}" y="{H-B+40}" font-size="12" fill="{MUTED}" text-anchor="middle">Price drop before anyone can liquidate</text>'
    for kind, col, label in (('tight', S2, 'Tight book (150-200%)'), ('typical', S1, 'Typical book (median ~220%)'), ('cautious', S3, 'Cautious book (median ~290%)')):
        pts = [(d, 100 * r[f'{kind}|sp50|drop{d}']['loans_ended_short'] / 500) for d in drops]
        body += f'<polyline points="{" ".join(f"{x(d):.1f},{y(v):.1f}" for d, v in pts)}" fill="none" stroke="{col}" stroke-width="2"/>'
        for d, v in pts:
            body += f'<circle cx="{x(d):.1f}" cy="{y(v):.1f}" r="4" fill="{col}" stroke="{SURF}" stroke-width="2"><title>{label}: -{d}% drop, {v:.1f}% of loans end short</title></circle>'
        body += f'<text x="{x(60)+8:.1f}" y="{y(pts[-1][1])+4:.1f}" font-size="12" fill="{INK}">{label.split(" (")[0]}</text>'
    body += f'<line x1="{x(33.3):.1f}" x2="{x(33.3):.1f}" y1="{T}" y2="{H-B}" stroke="{INK}" stroke-dasharray="3 3"/>'
    body += f'<text x="{x(33.3)+4:.1f}" y="{T+12}" font-size="12" fill="{INK}">-33.3%: 150% loans hit 100%</text>'
    body += f'<text x="{L}" y="{H-6}" font-size="11" fill="{MUTED}">500 simulated loans, $100k IMD. "Short" = collateral after the 0.5% bonus worth less than the debt at the liquidation price.</text>'
    open(os.path.join(OUT, 'gap-shocks.svg'), 'w').write(frame(W, H, 'Loans ending short versus size of a sudden drop', body))

def lock_chart():
    circ, price = 362.186e6, 0.02659
    sizes = [10_000, 50_000, 100_000, 250_000, 500_000, 1_000_000]
    W, H, L, R, T, B = 760, 316, 64, 24, 48, 66
    bw = (W - L - R) / len(sizes)
    ymax = 30
    y = lambda v: T + (1 - v / ymax) * (H - T - B)
    body = f'<text x="{L}" y="26" font-size="15" font-weight="700" fill="{INK}">GNOT locked as a share of circulating supply, at an average 250% collateral ratio</text>'
    body += axis_y(L, W - R, y, [0, 10, 20, 30], lambda t: f'{t}%')
    for i, s in enumerate(sizes):
        pct = 100 * s * 2.5 / price / circ
        x0 = L + i * bw + bw * 0.22
        body += f'<path d="M{x0:.1f},{y(0):.1f} V{y(pct)+4:.1f} q0,-4 4,-4 h{bw*0.56-8:.1f} q4,0 4,4 V{y(0):.1f} Z" fill="{S1}"><title>${s:,} IMD: {s*2.5/price/1e6:.1f}M GNOT, {pct:.1f}% of circulating</title></path>'
        body += f'<text x="{x0+bw*0.28:.1f}" y="{y(pct)-6:.1f}" font-size="12" fill="{INK}" text-anchor="middle">{pct:.1f}%</text>'
        lab = f'${s/1000:.0f}k' if s < 1e6 else '$1M'
        body += f'<text x="{x0+bw*0.28:.1f}" y="{H-B+20}" font-size="12" fill="{MUTED}" text-anchor="middle">{lab}</text>'
    body += f'<text x="{(L+W-R)/2:.0f}" y="{H-B+40}" font-size="12" fill="{MUTED}" text-anchor="middle">IMD in circulation</text>'
    body += f'<text x="{L}" y="{H-6}" font-size="11" fill="{MUTED}">GNOT at $0.02659 (Kraken, Dec 27). Circulating supply 362.186M (CoinGecko). Locked GNOT = IMD x 2.5 / price.</text>'
    open(os.path.join(OUT, 'gnot-locked.svg'), 'w').write(frame(W, H, 'GNOT locked versus IMD supply', body))

def flow_chart():
    W, H = 760, 360
    lanes = [
        ('Borrowers', 'pay 0.5% once on each IMD borrowed', 'Savers (sIMD)', 'minted as IMD into the savings vault'),
        ('Redeemers', 'pay 0.5% of the GNOT they take out', 'Stability Pool', 'shared as GNOT among IMD depositors'),
        ('Unsafe loans', 'collateral seized below 150%', 'Stability Pool', 'GNOT in return for the IMD it burns'),
        ('Unsafe loans', 'pay 0.5% of collateral + 0.5 IMD', 'Liquidators', 'whoever sends the liquidation'),
        ('Imara team', 'earns nothing from the protocol', 'Price feed', 'pays about 0.15 GNOT a day per poster'),
    ]
    b = (f'<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="{INK}"/></marker></defs>'
         f'<text x="24" y="30" font-size="15" font-weight="700" fill="{INK}">Who pays and who earns, as the mainnet code is written</text>')
    for i, (a, at, c, ct) in enumerate(lanes):
        y = 52 + i * 60
        fill = '#f7e9e1' if a == 'Imara team' else '#efeee6'
        b += f'<rect x="24" y="{y}" width="200" height="48" rx="10" fill="{fill}" stroke="{GRID}"/>'
        b += f'<text x="124" y="{y+29}" font-size="13" font-weight="700" fill="{INK}" text-anchor="middle">{a}</text>'
        b += f'<line x1="232" y1="{y+24}" x2="520" y2="{y+24}" stroke="{INK}" stroke-width="1.5" marker-end="url(#a)"/>'
        b += f'<text x="376" y="{y+17}" font-size="11.5" fill="{INK}" text-anchor="middle">{at}</text>'
        b += f'<rect x="528" y="{y}" width="208" height="48" rx="10" fill="#efeee6" stroke="{GRID}"/>'
        b += f'<text x="632" y="{y+21}" font-size="13" font-weight="700" fill="{INK}" text-anchor="middle">{c}</text>'
        b += f'<text x="632" y="{y+38}" font-size="11" fill="{MUTED}" text-anchor="middle">{ct}</text>'
    open(os.path.join(OUT, 'fee-flows.svg'), 'w').write(frame(W, H, 'Fee flows in Imara', b))

for f in (price_chart, dec24_chart, gap_chart, lock_chart, flow_chart):
    f()
print(sorted(os.listdir(OUT)))
