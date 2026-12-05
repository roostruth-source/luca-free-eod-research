"""Frozen LUCA observation formulas from the five-day board."""

from datetime import datetime, timedelta
from math import isfinite
from decimal import Decimal
from statistics import mean

def metrics(series, cutoff):
    lookup = {datetime.fromisoformat(b['t']):b for b in series}
    bars = [lookup.get(cutoff-timedelta(minutes=i)) for i in range(6,0,-1)]
    if any(b is None or min(b['o'],b['h'],b['l'],b['c'],b['v']) <= 0 for b in bars):
        return None
    last = bars[-1]
    volume = last['v']/mean(b['v'] for b in bars[:-1])
    low = (last['l']/bars[-3]['l']-1)*100
    breakout = (last['c']/max(b['h'] for b in bars[:-1])-1)*100
    return [volume if volume>=2 else None, low if bars[-3]['l']<bars[-2]['l']<last['l'] else None, breakout if breakout>0 else None]

def snapshot(series, cutoff):
    lookup = {datetime.fromisoformat(b['t']):b for b in series}
    six = [lookup.get(cutoff-timedelta(minutes=i)) for i in range(6,0,-1)]
    base = metrics(series,cutoff)
    if base is None:
        return None
    last=six[-1]
    def vwap(bars):
        if any(not isinstance(b.get('vw'),(int,float)) or not isfinite(b['vw']) or b['vw']<=0 for b in bars):
            return None
        return sum(b['vw']*b['v'] for b in bars)/sum(b['v'] for b in bars)
    prev,now=vwap(six[:-1]),vwap(six)
    reclaim=None
    if prev and now and six[-2]['c']<=prev and last['c']>now:
        reclaim=(last['c']/now-1)*100
    floor=min(b['l'] for b in six[:-1])
    rebound=(last['c']/last['l']-1)*100 if last['l']<floor and last['c']>floor else None
    return dict(price=last['c'],scores=base+[reclaim,rebound],vwapOK=bool(prev and now))

def evaluate(lookup, cutoff, price):
    highs = []
    for i in range(60):
        start = cutoff + timedelta(minutes=i)
        bar = lookup.get(start)
        if bar and isinstance(bar.get('h'), (float, int)) and isfinite(bar['h']) and bar['h'] > 0 and bar.get('v', 0) > 0:
            highs.append((start, Decimal(str(bar['h']))))
    results = {}
    for pct in (5, 10):
        threshold = Decimal(str(price)) * (100 + pct) / 100
        minute = next((t for t, high in highs if high >= threshold), None)
        state = '도달' if minute else '미도달' if len(highs) == 60 else '미판정'
        results[str(pct)] = dict(state=state, first=minute.strftime('%H:%M') if minute else None)
    return dict(minutes=len(highs), targets=results)
