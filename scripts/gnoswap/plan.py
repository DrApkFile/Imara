#!/usr/bin/env python3
"""Integer pool initialization; opening ratio targets the peg using fresh market quotes."""
import argparse,json,math,sys,time
from pathlib import Path
Q96=1<<96

def opening_price(price8):
 if not isinstance(price8,int) or price8<=0:raise ValueError('positive GNOT/USD quote required')
 sqrt=math.isqrt((100000000<<192)//price8)
 native=(1000000*sqrt*sqrt+(1<<192)-1)//(1<<192)
 if native>27000000:raise ValueError('1 IMD would exceed the 27 GNOT liquidity cap')
 return {'gnot_usd_8':price8,'sqrtPriceX96':str(sqrt),'imd_micro':1000000,'wugnot_desired':27000000,'wugnot_at_open':native,'minWugnot':native*99//100,'fee':3000,'tickLower':-887220,'tickUpper':887220}

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,default=Path('evidence/gnoswap/pool-plan.json'));a=parser.parse_args()
 sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'attester'));import bot
 quotes,median,fixed=bot.collect();plan=opening_price(fixed)
 plan.update(market_median_usd=str(median),fetched_at=int(time.time()),sources=[dict(q.__dict__,usd=str(q.usd),updated_at=str(q.updated_at)) for q in quotes],deadline=int(time.time())+900,opening_ratio='LP initialization targeting $1/IMD, not an executed market trade or an oracle post')
 a.out.write_text(json.dumps(plan,indent=2)+'\n');print(json.dumps(plan,indent=2))
if __name__=='__main__':main()
