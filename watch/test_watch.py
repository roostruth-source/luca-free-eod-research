"""Offline tests, including a synthetic two-check sequence. No secrets or network."""
import json
import tempfile
import unittest
from datetime import date, datetime, timedelta
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlencode
from zipfile import ZipFile

from model import snapshot
from report import report
from watch import NY, SAFETY, SYMBOLS, cutoff, gate, previous

class Offline(unittest.TestCase):
    def setUp(self):
        self.day=date(2026,12,7)
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.state=self.root/'ledger'

    def fixture(self,slot='1020',defect=None):
        key='2026-12-07-'+slot
        path=self.root/(key+'.zip')
        close=cutoff(self.day,slot)
        run='1234'
        info=dict(key=key,run=run,sha='a'*40,safety=SAFETY)
        windows=[('signal',close-timedelta(minutes=6),6)]
        if slot=='1150':
            info['previous']='2026-12-07-1020'
            windows.append(('followup',cutoff(self.day,'1020'),60))
        with ZipFile(path,'w') as z:
            z.writestr('private-evidence/run.json',json.dumps(info))
            for kind,start,n in windows:
                end=start+timedelta(minutes=n-1)
                q=dict(symbols=','.join(SYMBOLS),timeframe='1Min',feed='sip',sort='asc',adjustment='raw',asof='-',start=start.isoformat(),end=end.isoformat(),limit=10000)
                if defect=='source':q['feed']='iex'
                bars={sym:[dict(t=(start+timedelta(minutes=i)).isoformat(),o=10,h=11,l=9,c=10,v=100,vw=10) for i in range(n)] for sym in SYMBOLS[:3]}
                if kind=='signal':
                    bars[SYMBOLS[0]][-1]['v']=200
                    bars[SYMBOLS[2]][-1].pop('vw')
                if defect=='order':
                    bars[SYMBOLS[0]].reverse()
                raw=json.dumps(dict(bars=bars,next_page_token='more' if defect=='token' else None)).encode()
                stamp=(close+timedelta(minutes=0 if defect=='early' else 20)).isoformat()
                page=dict(file='page-1.json',requested=stamp,received=stamp,url='https://data.alpaca.markets/v2/stocks/bars?'+urlencode(q),sha256=sha256(raw).hexdigest())
                if defect=='hash':page['sha256']='0'*64
                prefix='private-evidence/'+kind+'/'
                z.writestr(prefix+'page-1.json',raw)
                z.writestr(prefix+'manifest.json',json.dumps(dict(status='INCOMPLETE' if defect=='failure' else 'COMPLETE',pages=[page])))
        return path,self.state,key,run,'a'*40

    def test_two_checks(self):
        a=report(*self.fixture())
        self.assertEqual([r['status'] for r in a['rows']],['포착','무신호']+['자료 부족']*10)
        b=report(*self.fixture('1150'))
        self.assertEqual(b['outcomes'][SYMBOLS[0]]['changes'],{'5':0,'15':0,'30':0,'60':0})
        self.assertEqual(b['outcomes'][SYMBOLS[0]]['targets']['10']['state'],'도달')

    def test_evidence_errors(self):
        for defect in ('token','early','hash','order','source','failure'):
            with self.subTest(defect=defect):
                args=list(self.fixture(defect=defect))
                args[1]=self.root/defect
                r=report(*args)
                self.assertEqual(r['rows'],[])
                self.assertIn('signal_error',r)

    def test_calendar(self):
        for day,slot in [('2026-12-06','1020'),('2026-12-25','1150'),('2026-12-24','1320'),('2029-01-02','1020')]:
            with self.assertRaises(ValueError):
                gate(day+'-'+slot,cutoff(date.fromisoformat(day),slot)+timedelta(minutes=20))
        self.assertEqual(previous(date(2026,12,28),'1020'),(date(2026,12,24),'1150'))
        self.assertIsNone(previous(self.day,'1020'))
        with self.assertRaises(ValueError):
            gate('2026-12-07-1020',cutoff(self.day,'1020')+timedelta(minutes=45))

    def test_immutable(self):
        args=self.fixture()
        r=report(*args)
        self.assertEqual(report(*args),r)
        with self.assertRaises(ValueError):
            report(*self.fixture(defect='token'))

    def test_binding(self):
        args=list(self.fixture())
        args[-1]='b'*40
        with self.assertRaises(ValueError):
            report(*args)

    def test_missing_previous(self):
        self.assertIn('followup_error',report(*self.fixture('1150')))

if __name__=='__main__':
    unittest.main()
