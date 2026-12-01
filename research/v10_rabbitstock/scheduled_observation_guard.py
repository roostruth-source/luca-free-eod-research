"""Fail-closed 15-minute scheduler gate for read-only LUCA V10 observations."""

from __future__ import annotations

import argparse
from datetime import datetime, time, timezone
import json
from pathlib import Path
from zoneinfo import ZoneInfo

from prospective_outcomes import (
    NYSE_EARLY_EQUITY_CLOSES,
    SUPPORTED_NYSE_CALENDAR_YEARS,
    _known_closed_equity_session,
)

ET = ZoneInfo("America/New_York")
EXPECTED_BRANCHES = {"main", "research/v10-rabbitstock-eval"}
EXPECTED_APPROVAL = "RUN_V10_SCHEDULED_WATCH_ONLY"


def evaluate(now: datetime, event_name: str, ref_name: str,
             approval: str = "") -> dict:
    if now.tzinfo is None:
        raise ValueError("now_timezone_required")
    local = now.astimezone(ET)
    reasons: list[str] = []

    if event_name not in {"schedule", "workflow_dispatch"}:
        reasons.append("UNSUPPORTED_EVENT")
    if ref_name not in EXPECTED_BRANCHES:
        reasons.append("WRONG_RESEARCH_BRANCH")
    if event_name == "workflow_dispatch" and approval != EXPECTED_APPROVAL:
        reasons.append("MANUAL_APPROVAL_REQUIRED")
    # Allow up to five minutes of runner startup delay; session checks still use actual time.
    if event_name == "schedule" and local.minute % 15 > 5:
        reasons.append("NOT_A_SCHEDULED_15_MINUTE_SLOT")
    if local.year not in SUPPORTED_NYSE_CALENDAR_YEARS:
        reasons.append("NYSE_CALENDAR_YEAR_NOT_SUPPORTED")
    elif _known_closed_equity_session(local.date()):
        reasons.append("NYSE_WEEKEND_OR_FULL_CLOSURE")

    minute = local.hour * 60 + local.minute
    regular_close = 13 * 60 if local.date() in NYSE_EARLY_EQUITY_CLOSES else 16 * 60
    session = "OUTSIDE_SUPPORTED_SESSION"
    if 4 * 60 + 6 <= minute < 9 * 60 + 30:
        session = "PREMARKET"
    elif 9 * 60 + 36 <= minute < regular_close:
        session = "REGULAR"
    elif 16 * 60 + 6 <= minute < 20 * 60:
        session = "AFTER_HOURS"
        if local.date() in NYSE_EARLY_EQUITY_CLOSES:
            reasons.append("EARLY_CLOSE_EXTENDED_FEED_UNVERIFIED")
    else:
        reasons.append("OUTSIDE_SUPPORTED_IEX_COLLECTION_WINDOW")

    # Stable UTC slot identity for downstream observation deduplication.
    utc = now.astimezone(timezone.utc)
    slot = utc.replace(minute=(utc.minute // 15) * 15, second=0, microsecond=0)
    allowed = not reasons
    return {
        "schema_version": "LUCA_V10_SCHEDULE_GUARD_1",
        "run_scan": allowed,
        "decision": "RUN_READ_ONLY_SCAN" if allowed else "SKIP_NO_MARKET_REQUEST",
        "reasons": reasons,
        "decision_ko": "관찰용 종목 탐색 허용 (자동주문 금지)" if allowed else "안전 조건 미충족으로 종목 탐색 건너뜀",
        "checked_at_utc": now.astimezone(timezone.utc).isoformat(),
        "new_york_time": local.isoformat(),
        "market_session": session,
        "branch": ref_name,
        "cadence_minutes": 15,
        "observation_slot_utc": slot.isoformat(),
        "schedule_delay_tolerance_minutes": 5,
        "calendar_year": local.year,
        "calendar_source_status": "NYSE_2026_2028_KNOWN_CLOSURES_ONLY",
        "WATCH_ONLY": True,
        "NO_ORDERS": True,
        "validation_status": "NOT_VALIDATED",
    }


def recheck(previous: dict, current: dict) -> dict:
    """Never migrate a scheduled observation into a different slot or session."""
    reasons = list(current["reasons"])
    if not previous.get("run_scan"):
        reasons.append("INITIAL_GATE_BLOCKED")
    for key in ("observation_slot_utc", "market_session", "branch"):
        if previous.get(key) != current.get(key):
            reasons.append("RECHECK_CHANGED_" + key.upper())
    return {**current, "reasons": reasons, "run_scan": not reasons,
            "decision": "SKIP_NO_MARKET_REQUEST" if reasons else "RUN_READ_ONLY_SCAN",
            "decision_ko": "안전 조건 미충족으로 종목 탐색 건너뜀" if reasons else "관찰용 종목 탐색 허용 (자동주문 금지)"}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--now")
    parser.add_argument("--event-name", required=True)
    parser.add_argument("--ref-name", required=True)
    parser.add_argument("--approval", default="")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--github-output", type=Path)
    parser.add_argument("--previous-gate", type=Path)
    args = parser.parse_args()
    now = (datetime.fromisoformat(args.now.replace("Z", "+00:00"))
           if args.now else datetime.now(timezone.utc))
    result = evaluate(now, args.event_name, args.ref_name, args.approval)
    if args.previous_gate:
        result = recheck(json.loads(args.previous_gate.read_text()), result)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    if args.github_output:
        with args.github_output.open("a", encoding="utf-8") as handle:
            handle.write("run_scan=" + str(result["run_scan"]).lower() + "\n")
    print(json.dumps(result, ensure_ascii=False))
    # A skipped slot is a successful, intentional no-op—not a failed workflow.
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
