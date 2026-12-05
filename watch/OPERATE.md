# LUCA 장중 관찰
뉴욕 정규 거래일 10:20, 11:50, 13:20 점검. 각 점검은 20분 앞선 기준 시각까지 마감된 6개 분봉으로 과거 관찰판의 다섯 모델을 그대로 평가한다. 자료가 늦거나 빠지면 미판정. 실제 장중 전화 수신과 매매 성과는 아직 검증 중이다.
대상은 2026-11-27 기준 초소형주로 추정된 12종목. 미국 통합 과거 시세(SIP)만 사용한다. 휴장, 단축장, 특별 정지, 공개 저장소 여부, 무료 조건을 당일 먼저 확인한다. 달력 유효 기간은 2028년 말까지다.

## Collect
Only on research/luca-consensus-watch. Check working code and workflow blobs against deployment commit before writing. Ensure this slot has no previous marker, commit history, archive or run. If any exists or a write response is ambiguous, inspect only. Do not retry a write. For an eligible slot add just watch/requests/YYYY-MM-DD-HHMM.once with one UTF-8 line WATCH_ONLY NO_ORDERS YYYY-MM-DD-HHMM followed by LF. Use HHMM from 1020, 1150 or 1320. Follow that exact push run, attempt 1. Never rerun. Branch archives contain only CMS ciphertext. Public repo, standard Linux, existing Alpaca secrets, GET historical bars only.

## Read privately
Use the owner's private recovery package and its included challenge to confirm decryption before creating the slot. No display or upload of private key or secret values. Decode the contents of the archive .cms.b64 file from base64 to DER (a GitHub Contents API base64 envelope requires decoding that outer layer first). Decrypt locally with OpenSSL cms -decrypt -binary -inform DER -inkey PRIVATE_PEM -in result.cms -out raw.zip in a private directory. On branch archive failure inspect the same run's encrypted-recovery artifact. Keep any partial evidence private. Failed storage or incomplete capture must be reported.
Run python report.py raw.zip ledger YYYY-MM-DD-HHMM GITHUB_RUN_ID TRIGGER_COMMIT_SHA using identity from the matching GitHub Actions run. It verifies origin, request windows, times, page chain, hashes, bar order and price range. Persist raw.zip and slot JSON privately, keyed by slot. If needed rehydrate old records from the encrypted GitHub archives in chronological order. Use python board.py ledger LUCA_Forward.html to rebuild. Do not overwrite prior signal records or silently discard partial evidence.

## 알림과 성적
다섯 조건이 많이 겹친 종목부터 공동 순위로 표시. 거래량 유입, 저점 상승, 단기 돌파, 평균가 회복, 저점 회복의 종목별 점수도 제공한다. 신호가 확정된 분봉 마감, 실제 조회, 채팅 게시 시각을 구분한다. 직전 점검에서 이미 기록한 종목만 5·15·30·60분 뒤 가격과 60분 안에 +5%·+10% 도달 여부를 비교한다. 20분 지연 특성상 기준 봉 5분·15분 뒤는 알림 이전일 수 있다. 기록이 없으면 미판정. 비교 기준은 봉 마감 가격이며 실제 체결을 뜻하지 않는다.
NOT_VALIDATED / SEC_UNVERIFIED / D / NO_ORDERS
