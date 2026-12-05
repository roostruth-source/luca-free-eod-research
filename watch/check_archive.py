"""Compare every frozen score to the delivered five-day board, offline."""
import json
import re
import sys
from datetime import date
from pathlib import Path
from model import snapshot
from watch import SYMBOLS, cutoff

desk, html=map(Path,sys.argv[1:])
sys.path.insert(0,str(desk.resolve()))
from observe import load_archive

records=json.loads(re.search(r'const records=(.*?);\n',html.read_text()).group(1))
idx={(r['day'],r['sym']):r for r in records}
tested=0
for p in sorted((desk/'inputs').glob('*-sip.zip')):
    day=load_archive(p)
    for sym in SYMBOLS:
        row=idx[(day['date'],sym)]
        expected=row['data']
        if expected:
            expected={k:expected[k] for k in ('price','scores','vwapOK')}
        got=snapshot(day['bars'][sym],cutoff(date.fromisoformat(day['date']),'1020'))
        assert got==expected,(p,sym)
        tested+=1
assert tested==len(idx)==60
print('60/60 archived symbol-days matched; price, five scores and VWAP coverage.')
