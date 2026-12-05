"""Build a private phone-friendly board from verified, immutable observations."""
from collections import Counter
from html import escape
import json
from pathlib import Path
from sys import argv
from watch import SAFETY

MODELS=['거래량 유입','저점 상승','단기 돌파','평균가 회복','저점 회복']

def build(state):
    records=sorted((json.loads(p.read_text()) for p in state.glob('????-??-??-????.json')),key=lambda r:r['key'],reverse=True)
    outcomes={r['previous']:r['outcomes'] for r in records if r.get('previous')}
    parts=[]
    for r in records:
        counts=Counter(x['status'] for x in r['rows'])
        key=r['key']
        parts.append(f'<section><h2>{escape(key[:10])}　{escape(key[-4:-2])}:{escape(key[-2:])} 점검</h2>')
        parts.append('<p>기준 봉 마감 '+escape(r['signal_knowable_at'])+' · 응답 '+escape(r.get('received_at','미확인'))+'</p>')
        if 'signal_error' in r:
            parts.append('<strong>이번 신호 미판정 · '+escape(r['signal_error'])+'</strong>')
        else:
            parts.append(f'<p>포착 {counts["포착"]} · 무신호 {counts["무신호"]} · 자료 부족 {counts["자료 부족"]}</p>')
        if 'followup_error' in r:
            parts.append('<p>이전 점검 후속 자료 미판정 · '+escape(r['followup_error'])+'</p>')
        def number(row):
            return sum(v is not None for v in row['data']['scores']) if row['data'] else 0
        ordered=sorted(r['rows'],key=lambda x:(-number(x),x['symbol']))
        for row in ordered:
            count=number(row)
            symbol=escape(row['symbol'])
            rank=(str(1+sum(number(o)>count for o in ordered))+'위 · ') if count else ''
            parts.append(f'<details><summary>{rank}<b>{symbol}</b>　{escape(row["status"])}'+(f' · {count}/5' if count else '')+'</summary>')
            if row['data']:
                parts.append('<p>기준 가격 $'+str(row['data']['price'])+'</p>')
                if not row['data']['vwapOK']:
                    parts.append('<p>거래량 가중평균 가격 자료 부족</p>')
                for idx,value in enumerate(row['data']['scores']):
                    if value is None:
                        continue
                    pos=1+sum(other['data'] is not None and other['data']['scores'][idx] is not None and other['data']['scores'][idx]>value for other in ordered)
                    unit='배' if idx==0 else '%'
                    parts.append(f'<p>{MODELS[idx]} {pos}위 · {value:.2f}{unit}</p>')
            after=outcomes.get(key,{}).get(row['symbol'])
            if after:
                parts.append('<p>'+'　'.join(f'{h}분 '+('미판정' if v is None else f'{v:+.2f}%') for h,v in after['changes'].items())+'</p>')
                parts.append('<p>'+'　'.join('+'+k+'% '+escape(v['state']) for k,v in after['targets'].items())+'</p>')
            else:
                parts.append('<p>후속 성적 미확인</p>')
            parts.append('</details>')
        parts.append('</section>')
    if not records:
        parts.append('<section><h2>첫 관찰 대기</h2><p>새 점검 기록 0건. 첫 점검의 원본을 확인하면 이곳에 순위가 표시됩니다.</p></section>')
    return """<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>LUCA 관찰판</title>
<style>*{box-sizing:border-box}body{margin:0;background:#101a22;color:#ecf4fa;font:16px/1.65 system-ui,sans-serif}main{max-width:760px;margin:auto;padding:24px 16px}h1,h2{line-height:1.25}section{background:#1a2936;border-radius:12px;padding:16px;margin:18px 0}summary{padding:12px 0;cursor:pointer}details{border-top:1px solid #455965}b,h2{color:#96eed7}footer{overflow-wrap:anywhere;color:#b5c9d5}p{overflow-wrap:anywhere}</style>
<main><h1>LUCA 장중 관찰판</h1><p>미국 초소형주 추정 12종목 · 20분 지연 통합 시세 · 뉴욕 시각</p><p>다섯 조건 중 많이 겹친 종목이 위에 옵니다. 종목을 누르면 모델별 순위와 이후 가격 변화를 볼 수 있습니다.</p>"""+''.join(parts)+'<footer>변동률은 기준 봉 마감 가격에서 계산합니다. 실제 매수 가격·수익률과 SEC 공시 위험은 미확인입니다.<br>'+SAFETY+'</footer></main></html>'

if __name__=='__main__':
    Path(argv[2]).write_text(build(Path(argv[1])))
