"""Single historical SIP request chain. No orders, paid fallback, redirects or retries."""
import json,os,sys
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.error import HTTPError
from pathlib import Path
from datetime import datetime,timezone
from hashlib import sha256
SYMBOLS='ZOOZ,CNTB,MENS,TIL,CUE,ASBP,RMTI,RCMT,CLNE,FUSB,SELF,OPXS,QXL,IZEA,SIDU,WSHP,MRAM,PBHC,HFFG,VGAS,SLNH,SPCB,VYGR,XHLD,VHUB,RANI,FLNT,SSII,CPBI,LSBK,BEEM,BLIN,SCLX,MYPS,SAIQ,DNMX,EZGO,FLXS,FUFU,RYM,WRAP,NMRA,BCBP,GLSI,STAK,MBBC,JRVR,GRAN,GAIA,ARBB,PAVM,MGYR,AMPG,WQEY,GSIW,PPSI,AOUT,PHIO,INTS,ARTW,CVV,AFCG,AMSF,KSCP,CLRB,NXH,PLUR,STRO,WHWK,EXYN,GIBO,ZSQR,HUDI,RXST,GWRS,LIMN,NKSH,RDNW,IDAI,NERV,INGN,TPCS,SPPL,SFWL,RDI,HOWL,COCH,DERM,ADUR,LTRX,KLTR,FGI,GAME,UCFI,PFX,MCHX,AGPU,LUCD,NWTG,UTMD'
URL='https://data.alpaca.markets/v2/stocks/bars'
FIXED=dict(symbols=SYMBOLS,timeframe='1Min',feed='sip',adjustment='raw',asof='-',sort='asc',limit='10000',
           start='2026-12-17T09:54:00-05:00',end='2026-12-17T14:19:00-05:00')
def clock():return datetime.now(timezone.utc)
def gate(t):
 if not datetime.fromisoformat('2026-12-17T14:40:00-05:00')<=t<datetime.fromisoformat('2026-12-18T03:00:00-05:00'):raise ValueError('window')
class NoRedirect(HTTPRedirectHandler):
 def redirect_request(self,*a,**kw):return None
def fetch(root,open_url,now,env):
 gate(now())
 if env['GITHUB_RUN_ATTEMPT']!='1' or env['GITHUB_REF']!='refs/heads/research/luca-pilot100-20261217-once':raise ValueError('scope')
 root.mkdir(mode=0o700)
 pages=[];seen=set()
 info=dict(type='UNVERIFIED',status='INCOMPLETE',run=env['GITHUB_RUN_ID'],sha=env['GITHUB_SHA'],attempt=1,
           safety='NOT_VALIDATED SEC_UNVERIFIED D NO_ORDERS',pages=pages)
 path=root/'manifest.json'
 def save():path.write_text(json.dumps(info,sort_keys=True))
 save()
 try:
  q=FIXED.copy()
  h={'APCA-API-KEY-ID':env['ALPACA_API_KEY_ID'],'APCA-API-SECRET-KEY':env['ALPACA_API_SECRET_KEY']}
  if not all(h.values()):raise ValueError('credentials')
  for i in range(1,101):
   url=URL+'?'+urlencode(q)
   sent=now();gate(sent)
   with open_url(Request(url,headers=h,method='GET'),timeout=25) as response:
    raw=response.read()
   rec=now();name=f'page-{i}.json'
   (root/name).write_bytes(raw)
   pages.append(dict(file=name,url=url,requested=sent.isoformat(),received=rec.isoformat(),sha256=sha256(raw).hexdigest()))
   save()
   obj=json.loads(raw)
   if not isinstance(obj['bars'],dict) or set(obj['bars'])-set(SYMBOLS.split(',')) or obj.get('error'):raise ValueError('response')
   token=obj['next_page_token']
   if token is None:
    info['status']='COMPLETE';save();return
   if not isinstance(token,str) or not token or token in seen:raise ValueError('token')
   seen.add(token);q['page_token']=token
  raise ValueError('limit')
 except Exception as exc:
  info['error']='HTTP '+str(exc.code) if isinstance(exc,HTTPError) else type(exc).__name__
  save()
  raise
if __name__=='__main__':
 try:fetch(Path('receipt'),build_opener(NoRedirect()).open,clock,os.environ)
 except Exception:sys.exit('Collection blocked or failed')
