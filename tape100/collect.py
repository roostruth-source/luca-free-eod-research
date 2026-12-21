import json,os,sys,time
from urllib.request import HTTPRedirectHandler,Request,build_opener
from urllib.error import HTTPError
from urllib.parse import urlencode
from pathlib import Path
from datetime import datetime,timezone
from hashlib import sha256
symbols='ADUR,AFCG,AGPU,AMPG,AMSF,AOUT,ARBB,ARTW,ASBP,BCBP,BEEM,BLIN,CLNE,CLRB,CNTB,COCH,CPBI,CUE,CVV,DERM,DNMX,EXYN,EZGO,FGI,FLNT,FLXS,FUFU,FUSB,GAIA,GAME,GIBO,GLSI,GRAN,GSIW,GWRS,HFFG,HOWL,HUDI,IDAI,INGN,INTS,IZEA,JRVR,KLTR,KSCP,LIMN,LSBK,LTRX,LUCD,MBBC,MCHX,MENS,MGYR,MRAM,MYPS,NERV,NKSH,NMRA,NWTG,NXH,OPXS,PAVM,PBHC,PFX,PHIO,PLUR,PPSI,QXL,RANI,RCMT,RDI,RDNW,RMTI,RXST,RYM,SAIQ,SCLX,SELF,SFWL,SIDU,SLNH,SPCB,SPPL,SSII,STAK,STRO,TIL,TPCS,UCFI,UTMD,VGAS,VHUB,VYGR,WHWK,WQEY,WRAP,WSHP,XHLD,ZOOZ,ZSQR'.split(',')
days=[('2026-12-17','trades'),('2026-12-18','bars'),('2026-12-18','trades')]
def query(day,token=None):
 if day not in days:raise ValueError()
 date,kind=day
 q=dict(symbols=','.join(symbols),start=date+'T09:54:00-05:00',end=date+('T14:19:00-05:00' if kind=='bars' else 'T14:19:59.999999999-05:00'),asof='-',feed='sip',sort='asc',limit=10000)
 if kind=='bars':q.update(timeframe='1Min',adjustment='raw')
 if token:q['page_token']=token
 return 'https://data.alpaca.markets/v2/stocks/'+kind+'?'+urlencode(q)
class NoRedirect(HTTPRedirectHandler):
 def redirect_request(self,*a,**kw):return None
def fetch(root,op,env):
 if (env['GITHUB_REPOSITORY'],env['GITHUB_REF'],env['GITHUB_RUN_ATTEMPT'],env['GITHUB_EVENT_NAME'])!=('roostruth-source/luca-free-eod-research','refs/heads/research/luca-tape100-1217-1218-once','1','push'):raise ValueError()
 def now():
  t=datetime.now(timezone.utc)
  if not '2026-12-21'<=t.date().isoformat()<='2026-12-21':raise ValueError()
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
    if len(pages)>=80:raise ValueError()
    url=query(day,token);time.sleep(.35);sent=now()
    with op(Request(url,headers=h,method='GET'),timeout=25) as resp:
     raw=resp.read()
    rec=now();name='page-%d.json'%(len(pages)+1)
    (root/name).write_bytes(raw)
    pages.append(dict(file=name,url=url,requested=sent,received=rec,sha256=sha256(raw).hexdigest()))
    save()
    obj=json.loads(raw)
    if not isinstance(obj[day[1]],dict) or set(obj[day[1]])-set(symbols) or obj.get('error'):raise ValueError()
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
