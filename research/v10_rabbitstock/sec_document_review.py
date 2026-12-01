"""Bounded, read-only SEC filing text triage; never clears financing risk."""

from __future__ import annotations

from html.parser import HTMLParser
import re
import urllib.request

from sec_access import validate_user_agent

ARCHIVE_URL = re.compile(
    r"https://www\.sec\.gov/Archives/edgar/data/\d{1,10}/\d{18}/[A-Za-z0-9._-]{1,150}\.(?:htm|html|txt)"
)
MAX_BYTES = 2_000_000
TERMS = {
    "ATM": re.compile(r"\bat[- ]the[- ]market\b", re.I),
    "ELOC": re.compile(r"equity line of credit|equity purchase agreement", re.I),
    "CB": re.compile(r"convertible (?:note|debenture|bond)", re.I),
    "WARRANT": re.compile(r"\bwarrants?\b", re.I),
    "REVERSE_SPLIT": re.compile(r"reverse (?:stock )?split|share consolidation", re.I),
    "MINIMUM_BID": re.compile(
        r"minimum (?:closing )?bid price(?: requirement)?|bid price deficiency", re.I),
    "LISTING_DEFICIENCY": re.compile(
        r"deficiency notice|not in compliance|noncompliance|continued listing requirements", re.I),
    "DELISTING_OR_HEARING": re.compile(
        r"delist(?:ing|ed)?|hearings? panel|panel hearing", re.I),
    "SHELF": re.compile(r"shelf registration|shelf offering", re.I),
    "LOCKUP": re.compile(r"lock[- ]up agreement", re.I),
    "PRC_OPERATIONS": re.compile(
        r"(?:substantially all|a majority) of (?:our|the company(?:'s)?) operations "
        r"(?:are |is )?(?:conducted|located|based) in (?:the )?"
        r"(?:People['’]s Republic of China|PRC|China)|"
        r"(?:our|the company(?:'s)?) (?:principal )?operations in "
        r"(?:the )?(?:People['’]s Republic of China|PRC|China)|"
        r"operations (?:are )?conducted (?:through|by) (?:our )?PRC "
        r"(?:subsidiar(?:y|ies)|VIEs?)",
        re.I),
}


class _VisibleText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.skip = 0
        self.parts: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() in {"script", "style"}:
            self.skip += 1

    def handle_endtag(self, tag):
        if tag.lower() in {"script", "style"} and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def fetch_filing(url: str, user_agent: str = "", opener=None) -> str:
    if not ARCHIVE_URL.fullmatch(url):
        raise ValueError("sec_archive_url_not_allowed")
    request = urllib.request.Request(url, headers={
        "User-Agent": validate_user_agent(user_agent),
        "Accept": "text/html,text/plain", "Accept-Encoding": "identity",
    }, method="GET")
    with (opener or urllib.request.urlopen)(request, timeout=20) as response:
        raw = response.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("sec_document_too_large")
    return raw.decode("utf-8", errors="replace")



PRICE_PATTERNS = {
    "EXERCISE_PRICE_MENTION": re.compile(r"\bexercise price\s+(?:of|equal to)\s+\$\s*(\d{1,5}(?:\.\d{1,8})?)\s+per share\b", re.I),
    "CONVERSION_PRICE_MENTION": re.compile(r"\bconversion price\s+(?:of|equal to)\s+\$\s*(\d{1,5}(?:\.\d{1,8})?)\s+per share\b", re.I),
}


def price_mentions(visible: str) -> list[dict]:
    """Text leads only: never infer instrument identity or current terms."""
    leads = []
    for kind, pattern in PRICE_PATTERNS.items():
        for match in pattern.finditer(visible):
            if float(match.group(1)) <= 0:
                continue
            leads.append({
                "kind": kind, "mentioned_price_usd": match.group(1),
                "context": visible[max(0, match.start()-180):match.end()+180],
                "price_verified": False, "active_verified": False,
                "status": "TEXT_MENTION_ONLY",
                "ko": "공시에 나온 가격 후보. 계약 종류, 현재 효력 및 가격 변경 여부 확인 필요.",
            })
            if len(leads) >= 20:
                return leads
    return leads


def review_text(document: str, url: str) -> dict:
    if not ARCHIVE_URL.fullmatch(url):
        raise ValueError("sec_archive_url_not_allowed")
    parser = _VisibleText()
    parser.feed(document)
    visible = re.sub(r"\s+", " ", " ".join(parser.parts)).strip()
    matches = []
    for label, pattern in TERMS.items():
        match = pattern.search(visible)
        if match:
            matches.append({
                "term": label,
                "context": visible[max(0, match.start() - 80):match.end() + 100],
            })
    return {
        "source_url": url,
        "matched_terms": matches,
        "price_mentions": price_mentions(visible),
        "status": "TEXT_TERMS_REQUIRE_HUMAN_REVIEW" if matches else "NO_TERMS_FOUND_NOT_CLEARED",
        "supply_clearance": False,
        "NO_ORDERS": True,
    }
