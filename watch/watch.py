"""One delayed SIP observation. Only public-key ciphertext may leave the runner."""
import json
import math
import os
import re
from datetime import date, datetime, timedelta, timezone
from hashlib import sha256
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
SYMBOLS = "CIGL,DCGO,IVVD,LABT,MEDS,MSS,NXAT,PAAI,RAYA,SOAR,VIVS,WETO".split(",")
SLOTS = {"1020": "10:00", "1150": "11:30", "1320": "13:00"}
HOLIDAYS = set("""2026-12-25 2027-01-01 2027-01-18 2027-02-15 2027-03-26
2027-05-31 2027-06-18 2027-07-05 2027-09-06 2027-11-25 2027-12-24
2028-01-17 2028-02-21 2028-04-14 2028-05-29 2028-06-19 2028-07-04
2028-09-04 2028-11-23 2028-12-25""".split())
EARLY = {"2026-12-24","2027-11-26","2028-07-03","2028-11-24"}
ROOT = Path("private-evidence")
SAFETY = "NOT_VALIDATED / SEC_UNVERIFIED / D / NO_ORDERS"

def session(day):
    return date(2026,12,7) <= day <= date(2028,12,31) and day.weekday()<5 and day.isoformat() not in HOLIDAYS

def cutoff(day,slot):
    return datetime.fromisoformat(f"{day}T{SLOTS[slot]}").replace(tzinfo=NY)

def previous(day,slot):
    if slot=="1150": return day,"1020"
    if slot=="1320": return day,"1150"
    day -= timedelta(days=1)
    while day>=date(2026,12,7) and not session(day): day -= timedelta(days=1)
    if not session(day): return None
    return day, "1150" if day.isoformat() in EARLY else "1320"

def gate(key,now):
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}-(1020|1150|1320)",key): raise ValueError("invalid slot")
    day=date.fromisoformat(key[:10])
    slot=key[-4:]
    start=cutoff(day,slot)+timedelta(minutes=20)
    if not session(day) or (day.isoformat() in EARLY and slot=="1320"): raise ValueError("session closed")
    if not start<=now<start+timedelta(minutes=25): raise ValueError("slot not due or stale")
    return day,slot

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args): return None

def fetch(start,end,folder):
    if end+timedelta(minutes=16)>datetime.now(timezone.utc): raise ValueError("SIP delay")
    folder.mkdir()
    query=dict(symbols=",".join(SYMBOLS),timeframe="1Min",feed="sip",adjustment="raw",asof="-",
               sort="asc",start=start.isoformat(),end=end.isoformat(),limit=10000)
    pages=[]
    seen=set()
    opener=build_opener(NoRedirect())
    headers={"APCA-API-KEY-ID":os.environ["ALPACA_API_KEY_ID"],"APCA-API-SECRET-KEY":os.environ["ALPACA_API_SECRET_KEY"]}
    manifest={"status":"INCOMPLETE","pages":pages}
    path=folder/"manifest.json"
    try:
        for n in range(1,101):
            url="https://data.alpaca.markets/v2/stocks/bars?"+urlencode(query)
            sent=datetime.now(timezone.utc).isoformat()
            with opener.open(Request(url,headers=headers),timeout=25) as response: raw=response.read()
            received=datetime.now(timezone.utc).isoformat()
            name=f"page-{n}.json"
            (folder/name).write_bytes(raw)
            pages.append(dict(file=name,url=url,requested=sent,received=received,sha256=sha256(raw).hexdigest()))
            path.write_text(json.dumps(manifest))
            obj=json.loads(raw)
            if not isinstance(obj["bars"],dict) or set(obj["bars"])-set(SYMBOLS):raise ValueError("invalid ticker response")
            token=obj["next_page_token"]
            if token is None:
                manifest["status"]="COMPLETE"
                return
            if not isinstance(token,str) or not token or token in seen:raise ValueError("invalid page token")
            seen.add(token)
            query["page_token"]=token
        raise ValueError("page limit")
    except Exception as exc:
        manifest["error"]=f"HTTP {exc.code}" if isinstance(exc,HTTPError) else type(exc).__name__
        raise
    finally:
        path.write_text(json.dumps(manifest))

def main():
    key=os.environ["SLOT_ID"]
    day,slot=gate(key,datetime.now(timezone.utc))
    ROOT.mkdir(exist_ok=False)
    info=dict(key=key,run=os.environ["GITHUB_RUN_ID"],sha=os.environ["GITHUB_SHA"],safety=SAFETY)
    prior=previous(day,slot)
    windows=[("signal",cutoff(day,slot)-timedelta(minutes=6),cutoff(day,slot)-timedelta(minutes=1))]
    if prior:
        priorcut=cutoff(*prior)
        info["previous"]=f"{prior[0]}-{prior[1]}"
        windows.append(("followup",priorcut,priorcut+timedelta(minutes=59)))
    (ROOT/"run.json").write_text(json.dumps(info))
    failed=False
    for name,start,end in windows:
        try:fetch(start,end,ROOT/name)
        except Exception:failed=True
    if failed:raise SystemExit("Incomplete collection; preserve available evidence")
if __name__=='__main__':main()
