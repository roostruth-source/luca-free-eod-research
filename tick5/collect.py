import json,os,sys,time
from urllib.request import HTTPRedirectHandler,Request,build_opener
from urllib.error import HTTPError
from urllib.parse import urlencode
from pathlib import Path
from datetime import datetime,timezone
from hashlib import sha256
symbols='CIGL,DCGO,IVVD,LABT,MEDS,MSS,NXAT,PAAI,RAYA,SOAR,VIVS,WETO'.split(',')
days=['2026-11-30','2026-12-01','2026-12-02','2026-12-03','2026-12-04']
def query(day,token=None):
 if day not in days:raise ValueError()
 q=dict(symbols=','.join(symbols),start=day+'T09:30:00-05:00',end=day+'T10:59:59.999999999-05:00',asof='-',feed='sip',sort='asc',limit=10000)
 if token:q['page_token']=token
 return 'https://data.alpaca.markets/v2/stocks/trades?'+urlencode(q)
class NoRedirect(HTTPRedirectHandler):
 def redirect_request(self,*a,**kw):return None
def fetch(root,op,env):
 if (env['GITHUB_REPOSITORY'],env['GITHUB_REF'],env['GITHUB_RUN_ATTEMPT'],env['GITHUB_EVENT_NAME'])!=('roostruth-source/luca-free-eod-research','refs/heads/research/luca-trades-20261130-1204-once','1','push'):raise ValueError()
 def now():
  t=datetime.now(timezone.utc)
  if not '2026-12-19'<=t.date().isoformat()<='2026-12-21':raise ValueError()
  return t.isoformat()
 now()
 root.mkdir(mode=0o700)
 pages=[]
 info=dict(type='UNVERIFIED',status='INCOMPLETE',run=env['GITHUB_RUN_ID'],sha=env['GITHUB_SHA'],attempt=1,safety='NOT_VALIDATED SEC_UNVERIFIED D NO_ORDERS',pages=pages)
 def save():(root/'manifest.json').write_text(json.dumps(info,sort_keys=True))
 save()
 try:
  h={'APCA-API-KEY-ID':env['ALPACA_API_KEY_ID'],'APCA-API-SECRET-KEY':env['ALPACA_API_SECRET_KEY']}
  if not all(h.values()):raise ValueError()
  for day in days:
   seen=set();token=None
   while True:
    if len(pages)>=50:raise ValueError()
    url=query(day,token);sent=now()
    with op(Request(url,headers=h,method='GET'),timeout=25) as resp:
     raw=resp.read()
    rec=now();name='page-%d.json'%(len(pages)+1)
    (root/name).write_bytes(raw)
    pages.append(dict(file=name,url=url,requested=sent,received=rec,sha256=sha256(raw).hexdigest()))
    save()
    obj=json.loads(raw)
    if not isinstance(obj['trades'],dict) or set(obj['trades'])-set(symbols) or obj.get('error'):raise ValueError()
    token=obj['next_page_token']
    if token is None:break
    if not isinstance(token,str) or not token or token in seen:raise ValueError()
    seen.add(token)
  info['status']='COMPLETE';save()
 except Exception as exc:
  info['error']='HTTP '+str(exc.code) if isinstance(exc,HTTPError) else type(exc).__name__;save();raise
if __name__=='__main__':
 try:fetch(Path('receipt'),build_opener(NoRedirect()).open,os.environ)
 except Exception:sys.exit('Collection failed')
