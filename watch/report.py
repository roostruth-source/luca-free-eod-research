"""Verify one decrypted archive against the GitHub run, then produce an offline observation."""
import argparse
import json
import math
import re
from datetime import date, datetime, timedelta
from hashlib import sha256
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from zipfile import ZipFile

from model import evaluate, snapshot
from watch import SAFETY, SYMBOLS, cutoff, gate, previous

def check(condition, message):
    if not condition:
        raise ValueError(message)

def read_window(z, kind, start, end, key):
    root = 'private-evidence/' + kind + '/'
    manifest = json.loads(z.read(root+'manifest.json'))
    pages = manifest['pages']
    check(manifest['status']=='COMPLETE' and 0<len(pages)<=100, 'Incomplete '+kind)
    expected = dict(symbols=','.join(SYMBOLS), timeframe='1Min', feed='sip', adjustment='raw',
                    asof='-', sort='asc', start=start.isoformat(), end=end.isoformat(), limit='10000')
    bars = {s:[] for s in SYMBOLS}
    tokens = set()
    received = None
    for n,page in enumerate(pages,1):
        name = f'page-{n}.json'
        check(page['file']==name, 'Page order')
        url = urlsplit(page['url'])
        check((url.scheme,url.netloc,url.path,url.fragment)==('https','data.alpaca.markets','/v2/stocks/bars',''), 'Source')
        check(parse_qs(url.query, strict_parsing=True)=={k:[v] for k,v in expected.items()}, 'Request parameters')
        sent = datetime.fromisoformat(page['requested'])
        current = datetime.fromisoformat(page['received'])
        gate(key,sent)
        check(end+timedelta(minutes=16)<=sent<=current and (not received or received<=sent),'Times')
        received = current
        raw = z.read(root+name)
        check(sha256(raw).hexdigest()==page['sha256'],'Page hash')
        response = json.loads(raw)
        for symbol, series in response['bars'].items():
            check(symbol in bars and isinstance(series,list),'Universe')
            for bar in series:
                t = datetime.fromisoformat(bar['t'])
                check(start<=t<=end and not (t.second or t.microsecond), 'Bar range')
                check(not bars[symbol] or datetime.fromisoformat(bars[symbol][-1]['t'])<t,'Bar order')
                prices = [bar[f] for f in ('l','o','c','h')]
                check(all(type(x) in (int,float) and math.isfinite(x) and x>0 for x in prices),'Price')
                check(prices[0]<=min(prices[1:3]) and max(prices[1:3])<=prices[3], 'High/low')
                check(type(bar['v']) is int and bar['v']>=0,'Volume')
                bars[symbol].append(bar)
        token = response['next_page_token']
        if n==len(pages):
            check(token is None,'Missing final page')
        else:
            check(isinstance(token,str) and token and token not in tokens,'Repeated token')
            tokens.add(token)
            expected['page_token']=token
    return bars, received.isoformat()

def report(path,state,key,run,commit):
    state.mkdir(parents=True,exist_ok=True)
    with ZipFile(path) as z:
        check(len(z.namelist())==len(set(z.namelist())), 'Duplicate archive paths')
        info = json.loads(z.read('private-evidence/run.json'))
        check(re.fullmatch(r'[0-9a-f]{40}',commit) and run.isdecimal(),'Run identity')
        check((info['key'],info['run'],info['sha'],info['safety'])==(key,run,commit,SAFETY),'Run mismatch')
        day,slot = date.fromisoformat(key[:10]),key[-4:]
        close = cutoff(day,slot)
        gate(key,close+timedelta(minutes=20))
        prior = previous(day,slot)
        prior_key = f'{prior[0]}-{prior[1]}' if prior else None
        check(info.get('previous')==prior_key, 'Prior slot mismatch')
        result = dict(info,signal_knowable_at=close.isoformat(),source='Alpaca delayed SIP',rows=[],outcomes={},
                      raw_sha256=sha256(path.read_bytes()).hexdigest())
        try:
            bars,result['received_at'] = read_window(z,'signal',close-timedelta(minutes=6),close-timedelta(minutes=1),key)
            for symbol in SYMBOLS:
                data = snapshot(bars[symbol],close)
                status = '자료 부족'
                if data:
                    if any(v is not None for v in data['scores']):
                        status = '포착'
                    elif data['vwapOK']:
                        status = '무신호'
                result['rows'].append(dict(symbol=symbol,status=status,data=data))
        except (ValueError,KeyError,TypeError,OverflowError) as error:
            result['rows']=[]
            result['signal_error']=str(error)
        if prior:
            try:
                prior_close = cutoff(*prior)
                follows,_ = read_window(z,'followup',prior_close,prior_close+timedelta(minutes=59),key)
                saved = state/(prior_key+'.json')
                if not saved.is_file():
                    result['followup_error']='이전 확정 기록 없음'
                else:
                    record=json.loads(saved.read_text())
                    check(record['key']==prior_key and record['signal_knowable_at']==prior_close.isoformat(),'Prior record identity')
                    for row in record['rows']:
                        if not row['data']:
                            continue
                        price = row['data']['price']
                        lookup = {datetime.fromisoformat(b['t']):b for b in follows[row['symbol']] if b['v']>0}
                        changes = {}
                        for h in (5,15,30,60):
                            bar=lookup.get(prior_close+timedelta(minutes=h-1))
                            changes[str(h)]=100*(bar['c']/price-1) if bar else None
                        result['outcomes'][row['symbol']] = dict(status=row['status'],changes=changes,**evaluate(lookup,prior_close,price))
            except (ValueError,KeyError,TypeError,OverflowError) as error:
                result['followup_error']=str(error)
    target=state/(key+'.json')
    payload=json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n'
    if target.exists():
        check(target.read_text()==payload,'Existing record differs')
    else:
        with target.open('x') as f:
            f.write(payload)
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for arg in ('zip','state','key','run','commit'):
        parser.add_argument(arg)
    args=parser.parse_args()
    r=report(Path(args.zip),Path(args.state),args.key,args.run,args.commit)
    print(json.dumps(r,ensure_ascii=False,indent=2))
