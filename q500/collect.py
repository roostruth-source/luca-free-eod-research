import json,os,sys,time
from urllib.request import HTTPRedirectHandler,Request,build_opener
from urllib.error import HTTPError
from urllib.parse import urlencode
from pathlib import Path
from datetime import datetime,timezone
from hashlib import sha256
from zoneinfo import ZoneInfo
dates=['2026-09-11', '2026-09-14', '2026-09-15', '2026-09-16', '2026-09-17', '2026-09-18', '2026-09-21', '2026-09-22', '2026-09-23', '2026-09-24', '2026-09-25', '2026-09-28', '2026-09-29', '2026-09-30', '2026-10-01', '2026-10-02', '2026-10-05', '2026-10-06', '2026-10-07', '2026-10-08', '2026-10-09', '2026-10-12', '2026-10-13', '2026-10-14', '2026-10-15', '2026-10-16', '2026-10-19', '2026-10-20', '2026-10-21', '2026-10-22', '2026-10-23', '2026-10-26', '2026-10-27', '2026-10-28', '2026-10-29', '2026-10-30', '2026-11-02', '2026-11-03', '2026-11-04', '2026-11-05', '2026-11-06', '2026-11-09', '2026-11-10']
books=[['AAOI', 'ACGL', 'ACIC', 'ACIU', 'ADPT', 'AEI', 'AEIS', 'AEVA', 'AGCC', 'AGEN', 'AGMB', 'AGMH', 'AGYS', 'AIOT', 'AIRE', 'ALHC', 'ALKS', 'ALMR', 'ALNT', 'APMD', 'APPN', 'APUR', 'APVO', 'ARKO', 'ARTW', 'ASTI', 'ASTL', 'ASUR', 'ATLX', 'ATNI', 'ATXG', 'AUC', 'AVT', 'AZ', 'AZIO', 'BANF', 'BATRK', 'BCG', 'BCML', 'BCPC', 'BCRX', 'BDTX', 'BEEM', 'BHF', 'BHST', 'BIOX', 'BIRD', 'BL', 'BLBD', 'BLDP', 'BLIN', 'BLIV', 'BMEA', 'BMR', 'BOF', 'BRID', 'BSBK', 'BSEM', 'BSVN', 'BSY', 'BTCT', 'BTQ', 'BTSG', 'BVFL', 'BWEN', 'BWMN', 'BXBL', 'CACC', 'CAI', 'CAPS', 'CAR', 'CBUS', 'CCEP', 'CDNL', 'CECO', 'CEPV', 'CFFN', 'CGC', 'CGCF', 'CGNX', 'CGTX', 'CHCI', 'CHCO', 'CHGA', 'CHRS', 'CHRW', 'CIGL', 'CIIT', 'CJMB', 'CLIR', 'CLWT', 'CMCT', 'CMPR', 'CMRC', 'COGT', 'COO', 'COSM', 'COYA', 'CPBI', 'CRCT', 'CRON', 'CROX', 'CRVO', 'CRVS', 'CTKB', 'CTNT', 'CTRN', 'CTW', 'CUPR', 'CWCO', 'CWST', 'CZWI', 'DEFT', 'DH', 'DLO', 'DLXY', 'DNLI', 'DNMX', 'DNTH', 'DNUT', 'DOMH', 'DPZ', 'DRVN', 'DTCX', 'DTST', 'DYNC', 'DYOR', 'EFOI', 'EGHT', 'ELMT', 'ELVN', 'EMPD', 'ENLT', 'ENPH', 'ENSG', 'EPSN', 'EQIX', 'ESLA', 'ESLT', 'ETON', 'EU', 'EUDA', 'EVGN', 'EVLV', 'EXE', 'EYE', 'EYPT', 'EZGO', 'FATE', 'FBIO', 'FBYD', 'FCUV', 'FDBC', 'FDSB', 'FEAM', 'FEIM', 'FELE', 'FENC', 'FFAI', 'FHTX', 'FISI', 'FLGT', 'FNUC', 'FRHC', 'FRMI', 'FRPH', 'FSLR', 'FTHM', 'FWONA', 'GANX', 'GBFH', 'GCGR', 'GCT', 'GDEV', 'GDHG', 'GDRX', 'GEMI', 'GH', 'GIFT', 'GIGM', 'GILD', 'GLNG', 'GLRE', 'GLSI', 'GMEX', 'GMHS', 'GOOGL', 'GPRE', 'GRAN', 'GRML', 'GRSD', 'GSAT', 'GTEN', 'GTLB', 'GYGY', 'HAS', 'HBCP', 'HCHL', 'HCIC', 'HCTI', 'HFFG', 'HGBL', 'HNRG', 'HTCR', 'HTZ', 'HUMA', 'HVII', 'HWKN', 'HYFM', 'HYPR', 'IA', 'IBRX', 'ICCM', 'IDYA', 'ILAG', 'IMMR', 'INM', 'INMB', 'INTC', 'INTS', 'INV', 'IPGP', 'IQST', 'ISTR', 'JAGX', 'JCTC', 'JLHL', 'JSPR', 'JWEL', 'JXG', 'KARD', 'KAZR', 'KBON', 'KFFB', 'KHC', 'KITT', 'KLRA', 'KPRX', 'KRAQ', 'KRNY', 'KRRO', 'KRT', 'KTCC', 'KTOS', 'KWM', 'KYNB', 'LAES', 'LASE', 'LCUT', 'LESL', 'LEXX', 'LFCR', 'LFUS', 'LFWD', 'LGIH', 'LIEN', 'LIF', 'LILAK', 'LINE', 'LINK', 'LNTH', 'LNZA', 'LPLA', 'LPSN', 'LSAK', 'LSTA', 'LYEL', 'MAMA', 'MAMK', 'MAMO', 'MBIO', 'MCFT', 'MDAI', 'MDLZ', 'MFI', 'MGEE', 'MGNI', 'MGNX', 'MGRX', 'MGYR', 'MIND', 'MIST', 'MLGO', 'MLTX', 'MMSI', 'MMYT', 'MNDR', 'MNTS', 'MQ', 'MSAI', 'MSFT', 'MTEX', 'MYGN', 'NCI', 'NCPL', 'NEGG', 'NEOG', 'NGNE', 'NHP', 'NHTC', 'NMRA', 'NMRK', 'NN', 'NSTS', 'NSYS', 'NTCL', 'NTGR', 'NTHI', 'NTRS', 'NVDA', 'NVNO', 'NWE', 'NWL', 'NXTS', 'OCC', 'OFAL', 'OFIX', 'OFLX', 'OGI', 'ONEW', 'OPAL', 'OPI', 'OPRT', 'OPTX', 'ORBS', 'ORIQ', 'OSUR', 'OXBR', 'PAHC', 'PAMT', 'PARA', 'PARK', 'PAX', 'PAYO', 'PBAM', 'PBK', 'PC', 'PCAR', 'PCB', 'PCRX', 'PCSA', 'PCTY', 'PEBK', 'PESI', 'PHAR', 'PICS', 'PLAY', 'PLBL', 'PLMR', 'PLRX', 'PLSE', 'PLTK', 'PMA', 'PODC', 'POET', 'PPC', 'PPHC', 'PPTA', 'PRAX', 'PRCT', 'PRQR', 'PRVA', 'PSHG', 'PSIG', 'PSKY', 'PTCT', 'PWRL', 'PYXS', 'QDEL', 'QMLS', 'RACD', 'RAIN', 'RARE', 'RCKY', 'REG', 'RELY', 'REYN', 'RFIL', 'RGS', 'RNAZ', 'ROAD', 'ROIV', 'ROMA', 'ROST', 'RRBI', 'RUBI', 'RUSHB', 'RXRX', 'RXT', 'SAFX', 'SAIA', 'SAIC', 'SAIH', 'SAIL', 'SANG', 'SBFG', 'SBLK', 'SCNX', 'SEER', 'SENEB', 'SENS', 'SFD', 'SFNC', 'SGMT', 'SHLS', 'SHOO', 'SIBN', 'SIDU', 'SILO', 'SINT', 'SKK', 'SLAB', 'SLSN', 'SLXN', 'SMCI', 'SMTK', 'SNDK', 'SNOA', 'SNTI', 'SOFI', 'SPOK', 'SRCE', 'SRTS', 'SSII', 'SSM', 'SSYS', 'STKE', 'STRT', 'SUIG', 'SVA', 'SWIM', 'SWKS', 'TANH', 'TAOP', 'TARA', 'TAYD', 'TCRT', 'TDUP', 'TECX', 'TENX', 'TIGO', 'TJGC', 'TLIH', 'TLSA', 'TNMG', 'TONX', 'TPST', 'TRBG', 'TREO', 'TRMK', 'TRON', 'TTD', 'TWG', 'TWLV', 'TYGO', 'TYRA', 'UCTT', 'UFCS', 'UG', 'ULCC', 'ULTA', 'UONE', 'UPLD', 'UPST', 'UTHR', 'VABK', 'VALU', 'VECO', 'VERI', 'VIP', 'VIRC', 'VITL', 'VOR', 'VRTX', 'VRXA', 'VSTM', 'VTVT', 'WAFD', 'WALD', 'WBTN', 'WBUY', 'WEN', 'WERN', 'WHLR', 'WSBC', 'WTFC', 'WVVI', 'WW', 'XAIR', 'XBP', 'XELB', 'XMAX', 'XP', 'ZBAO', 'ZBIO', 'ZENA', 'ZG', 'ZNB', 'ZOOZ', 'ZYME'], ['AAOI', 'ACGL', 'ACIC', 'ACIU', 'ADPT', 'AEI', 'AEIS', 'AEVA', 'AGCC', 'AGEN', 'AGMB', 'AGMH', 'AGYS', 'AIOT', 'AIRE', 'ALHC', 'ALKS', 'ALMR', 'ALNT', 'APMD', 'APPN', 'APUR', 'APVO', 'ARKO', 'ARTW', 'ASTI', 'ASTL', 'ASUR', 'ATLX', 'ATNI', 'ATXG', 'AUC', 'AVT', 'AZ', 'AZIO', 'BANF', 'BATRK', 'BCG', 'BCML', 'BCPC', 'BCRX', 'BDTX', 'BEEM', 'BHF', 'BHST', 'BIOX', 'BIRD', 'BL', 'BLBD', 'BLDP', 'BLIN', 'BLIV', 'BMEA', 'BMR', 'BOF', 'BRID', 'BSBK', 'BSEM', 'BSVN', 'BSY', 'BTCT', 'BTQ', 'BTSG', 'BVFL', 'BWEN', 'BWMN', 'BXBL', 'CACC', 'CAI', 'CAPS', 'CAR', 'CBUS', 'CCEP', 'CDNL', 'CECO', 'CEPV', 'CFFN', 'CGC', 'CGCF', 'CGNX', 'CGTX', 'CHCI', 'CHCO', 'CHGA', 'CHRS', 'CHRW', 'CIGL', 'CIIT', 'CJMB', 'CLIR', 'CLWT', 'CMCT', 'CMPR', 'CMRC', 'COGT', 'COO', 'COSM', 'COYA', 'CPBI', 'CRCT', 'CRON', 'CROX', 'CRVO', 'CRVS', 'CTKB', 'CTNT', 'CTRN', 'CTW', 'CUPR', 'CWCO', 'CWST', 'CZWI', 'DEFT', 'DH', 'DLO', 'DLXY', 'DNLI', 'DNMX', 'DNTH', 'DNUT', 'DOMH', 'DPZ', 'DRVN', 'DTCX', 'DTST', 'DYNC', 'DYOR', 'EFOI', 'EGHT', 'ELMT', 'ELVN', 'EMPD', 'ENLT', 'ENPH', 'ENSG', 'EPSN', 'EQIX', 'ESLA', 'ESLT', 'ETON', 'EU', 'EUDA', 'EVGN', 'EVLV', 'EXE', 'EYE', 'EYPT', 'EZGO', 'FATE', 'FBIO', 'FBYD', 'FCUV', 'FDBC', 'FDSB', 'FEAM', 'FEIM', 'FELE', 'FENC', 'FFAI', 'FHTX', 'FISI', 'FLGT', 'FNUC', 'FRHC', 'FRMI', 'FRPH', 'FSLR', 'FTHM', 'FWONA', 'GANX', 'GBFH', 'GCGR', 'GCT', 'GDEV', 'GDHG', 'GDRX', 'GEMI', 'GH', 'GIFT', 'GIGM', 'GILD', 'GLNG', 'GLRE', 'GLSI', 'GMEX', 'GMHS', 'GOOGL', 'GPRE', 'GRAN', 'GRML', 'GRSD', 'GSAT', 'GTEN', 'GTLB', 'GYGY', 'HAS', 'HBCP', 'HCHL', 'HCIC', 'HCTI', 'HFFG', 'HGBL', 'HNRG', 'HTCR', 'HTZ', 'HUMA', 'HWKN', 'HYFM', 'HYPR', 'IA', 'IBRX', 'ICCM', 'IDYA', 'ILAG', 'IMMR', 'INM', 'INMB', 'INTC', 'INTS', 'INV', 'IPGP', 'IQST', 'ISTR', 'JAGX', 'JCTC', 'JLHL', 'JSPR', 'JWEL', 'JXG', 'KARD', 'KAZR', 'KBON', 'KFFB', 'KITT', 'KLRA', 'KPRX', 'KRAQ', 'KRNY', 'KRRO', 'KRT', 'KTCC', 'KTOS', 'KYNB', 'LAES', 'LASE', 'LCUT', 'LESL', 'LEXX', 'LFCR', 'LFUS', 'LFWD', 'LGIH', 'LIEN', 'LIF', 'LILAK', 'LINE', 'LINK', 'LNTH', 'LNZA', 'LPLA', 'LSAK', 'LSTA', 'LYEL', 'MAMA', 'MAMK', 'MAMO', 'MBIO', 'MCFT', 'MDAI', 'MDLZ', 'MFI', 'MGEE', 'MGNI', 'MGNX', 'MGRX', 'MGYR', 'MIND', 'MIST', 'MLGO', 'MLTX', 'MMSI', 'MMYT', 'MNDR', 'MNTS', 'MQ', 'MSAI', 'MSFT', 'MTEX', 'MYGN', 'NCI', 'NCPL', 'NEGG', 'NEOG', 'NGNE', 'NHP', 'NHTC', 'NMRA', 'NMRK', 'NN', 'NSTS', 'NSYS', 'NTCL', 'NTGR', 'NTHI', 'NTRS', 'NVDA', 'NVNO', 'NWE', 'NWL', 'NXAT', 'NXTS', 'OCC', 'OFAL', 'OFIX', 'OFLX', 'OGI', 'ONEW', 'OPAL', 'OPI', 'OPRT', 'OPTX', 'ORBS', 'ORIQ', 'OSUR', 'OXBR', 'PAHC', 'PAMT', 'PARA', 'PARK', 'PAX', 'PAYO', 'PBAM', 'PBK', 'PC', 'PCAR', 'PCB', 'PCRX', 'PCSA', 'PCTY', 'PEBK', 'PESI', 'PHAR', 'PICS', 'PLAY', 'PLBL', 'PLMR', 'PLRX', 'PLSE', 'PLTK', 'PMA', 'PODC', 'POET', 'PPC', 'PPHC', 'PPTA', 'PRAX', 'PRCT', 'PRQR', 'PRVA', 'PSHG', 'PSIG', 'PSKY', 'PTCT', 'PWRL', 'PYXS', 'QDEL', 'QMLS', 'RACD', 'RAIN', 'RARE', 'RCKY', 'REG', 'RELY', 'REYN', 'RFIL', 'RGS', 'RNAZ', 'ROAD', 'ROIV', 'ROMA', 'ROST', 'RRBI', 'RUBI', 'RUSHB', 'RXRX', 'RXT', 'SAFX', 'SAIA', 'SAIC', 'SAIH', 'SAIL', 'SANG', 'SBFG', 'SBLK', 'SCNX', 'SEER', 'SENEB', 'SENS', 'SFD', 'SFNC', 'SGMT', 'SHLS', 'SHOO', 'SIBN', 'SIDU', 'SILO', 'SINT', 'SKK', 'SLAB', 'SLSN', 'SLXN', 'SMCI', 'SMTK', 'SNDK', 'SNOA', 'SNTI', 'SOFI', 'SPOK', 'SRCE', 'SRTS', 'SSII', 'SSM', 'SSYS', 'STKE', 'STRT', 'SUIG', 'SVA', 'SWIM', 'SWKS', 'SWRD', 'TANH', 'TAOP', 'TARA', 'TAYD', 'TCRT', 'TDUP', 'TECX', 'TENX', 'TIGO', 'TJGC', 'TLIH', 'TLSA', 'TNMG', 'TONX', 'TPST', 'TRBG', 'TREO', 'TRMK', 'TRON', 'TTD', 'TWG', 'TWLV', 'TYGO', 'TYRA', 'UCTT', 'UFCS', 'UG', 'ULCC', 'ULTA', 'UONE', 'UPLD', 'UPST', 'UTHR', 'VABK', 'VALU', 'VECO', 'VERI', 'VIP', 'VIRC', 'VITL', 'VOR', 'VRTX', 'VRXA', 'VSTM', 'VTVT', 'WAFD', 'WALD', 'WBTN', 'WBUY', 'WCCB', 'WDC', 'WEN', 'WERN', 'WHLR', 'WSBC', 'WTFC', 'WVVI', 'WW', 'XAIR', 'XBP', 'XELB', 'XMAX', 'XP', 'ZBAO', 'ZBIO', 'ZENA', 'ZG', 'ZNB', 'ZOOZ', 'ZYME']]
days=range(len(dates)*5)
def selection(day):return books[int(dates[day//5]>='2026-10-11')][100*(day%5):100*(day%5+1)]
def query(day,token=None):
 if day not in days:raise ValueError()
 def stamp(hm):return datetime.fromisoformat(dates[day//5]+'T'+hm).replace(tzinfo=ZoneInfo('America/New_York')).isoformat()
 q=dict(symbols=','.join(selection(day)),start=stamp('09:30'),end=stamp('14:29'),asof='-',feed='sip',timeframe='1Min',adjustment='raw',sort='asc',limit=10000)
 if token:q['page_token']=token
 return 'https://data.alpaca.markets/v2/stocks/bars?'+urlencode(q)
class NoRedirect(HTTPRedirectHandler):
 def redirect_request(self,*a,**kw):return None
def fetch(root,op,env):
 if (env['GITHUB_REPOSITORY'],env['GITHUB_REF'],env['GITHUB_RUN_ATTEMPT'],env['GITHUB_EVENT_NAME'])!=('roostruth-source/luca-free-eod-research','refs/heads/research/luca-q500-0911-1110-once','1','push'):raise ValueError()
 def now():
  t=datetime.now(timezone.utc)
  if not '2026-12-22'<=t.date().isoformat()<='2026-12-22':raise ValueError()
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
    if pages:time.sleep(max(0,.36-(time.monotonic()-last)))
    last=time.monotonic()
    if len(pages)>=750:raise ValueError()
    url=query(day,token);sent=now()
    with op(Request(url,headers=h,method='GET'),timeout=25) as resp:
     raw=resp.read()
    rec=now();name='page-%d.json'%(len(pages)+1)
    (root/name).write_bytes(raw)
    pages.append(dict(file=name,url=url,requested=sent,received=rec,sha256=sha256(raw).hexdigest()))
    save()
    obj=json.loads(raw)
    if not isinstance(obj['bars'],dict) or set(obj['bars'])-set(selection(day)) or obj.get('error'):raise ValueError()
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
