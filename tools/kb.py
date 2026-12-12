#!/usr/bin/env python3
"""kb.py: the tool for the vergoeding knowledge base. Python 3 standard library only.

Commands
  validate [--base REV]    check data, views and generated files; one line per failure; exit 1 on failure
  build                    regenerate views/verzekeraars-<year>[-n].md and export/publiceerbaar-<year>.json
  stale [--on DATE]        list claims, sources and practice facts past their recheck date
  find WORD...             search statements and quotes (all words must match)
  stats                    count claims by status and evidence
  changes --base REV       list claims, sources and practice facts new or changed since REV, and the
                           characters added to views; --ids prints changed claim IDs only; --check
                           fails when the change exceeds one scheduled run's bound

Writers of views (read-only)
  list [--topic T] [--payer P] [--status S] [--year Y] [--publishable]
                           one line per claim: ID, P if publishable (for year Y when given), status/evidence,
                           payer | product | part | period | recheck | statement

Checkers (read-only; run with `python3 -I`)
  sources-for ID...        print the sources of these claims: ID, URL, alternative URL ('-')
  passage --dir DIR ID...  per claim: the record, whether its quote is in DIR/<S-ID>.txt (made from
                           DIR/<S-ID>.raw when missing; a PDF is read with and without -layout), and the
                           lines around the passage

Scheduled runs (LOOP.md)
  sweep-plan               print one line per source: ID, kind (doc or bwb), URL, alternative URL ('-')
  sweep-report DIR         compare the downloads DIR/<S-ID>.raw (HTTP status in DIR/<S-ID>.code) with the
                           stored markers; write DIR/<S-ID>.txt; --record DATE stores the fetch date for
                           unchanged sources, the first marker of a source that had none, and fetch: failed
                           for failed ones (changed ones are left for research)
  reverify S-ID FILE       for a source whose text is unchanged (same marker), move verified and recheck of
                           its CONFIRMED claims whose quote is still in FILE; --apply writes, --date sets the day
  rollover-plan YEAR       per insurer: tier-2 sources of YEAR-1, candidate URLs for YEAR, and the core topics
                           with CONFIRMED claims for YEAR-1 but none for YEAR
  claims-revert --base REV ID...  put claims back exactly as they were at REV (a failed check)
  spread-rechecks DATE     for CONFIRMED claims verified on DATE whose recheck is the default, spread the
                           recheck dates over the second half of the interval (never later); --apply writes

Helpers for researchers and checkers. Run them with `python3 -I` when they read a download.
  text IN OUT              strip an HTML file, or normalise a pdftotext/XML file, into OUT; print its marker
  marker FILE              print the marker of a text file (first 12 hex of sha256 of the normalised text)
  quote ID FILE            look for the quote of claim ID in a text file; print FOUND or NOT FOUND
  recheck REF DATE         default recheck date for a source (S-xxx), a claim (C-xxxx), 'owner' or 'notfound'
  assign-ids               replace placeholder IDs (C-NEW-..., P-NEW-...) by the next free IDs
  show ID                  print one claim, source or practice record

Writing data while other agents work in parallel (all take a lock; JSON from an argument, '-' for stdin or @file):
  claims-add SLUG JSONL    append new claims to data/claims/SLUG.jsonl; each gets the next free C-ID (printed)
  claims-patch JSONL       update existing claims: each line {"id": "C-xxxx", <fields to set>}
  source-add JSONL         append new sources; each gets the next free S-ID (printed)
  source-set ID JSON       update fields of one source

The validator is the gate: a run may make it stricter, only the owner may make it looser.
"""
import argparse
import contextlib
import datetime as dt
import difflib
import fcntl
import os
import hashlib
import html
import html.parser
import json
import re
import signal
import subprocess
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
CLAIMS_DIR = DATA / "claims"
SOURCES_FILE = DATA / "sources.jsonl"
PRACTICE_FILE = DATA / "practice.jsonl"
TABLE_FILE = DATA / "table.jsonl"
VIEWS = ROOT / "views"
TOPIC_VIEWS = VIEWS / "onderwerpen"
SITE = ROOT / "site"
EXPORT = ROOT / "export"
SEED_REPORT = ROOT / "seed" / "vergoeding-research.md"
OPEN_QUESTIONS = VIEWS / "open-vragen.md"
KALENDER = VIEWS / "kalender.md"
QUEUE_FILE = ROOT / "QUEUE.md"
QUEUE_SECTIONS = ("## From the owner", "## Pending work", "## Proposals for the owner")
NOT_CLAIM_RULE_VIEWS = {"niet-beweren.md", "open-vragen.md"}  # may cite any status

VIEW_BUDGET = 8000  # characters per view
# Bounds of one scheduled run (CONSTITUTION.md); only the owner changes them.
MAX_RUN_CLAIMS = 40       # claim records added or changed
MAX_RUN_VIEW_CHARS = 5000  # characters added to views; generated views are exempt
RE_GENERATED_VIEW = re.compile(r"(^|/)views/verzekeraars-\d{4}(-\d+)?\.md$")

TOPICS = (
    "directe-toegang", "verwijzing", "basisverzekering", "aanvullende-verzekering", "eigen-risico",
    "niet-gecontracteerd", "therapeut-eisen", "tarieven", "online", "werk", "aov", "gemeentepolis",
    "belasting", "ggz-route", "coaching", "bezwaar", "overstappen", "kalender",
)
STATUSES = ("CONFIRMED", "WEAK", "NOT_FOUND", "REJECTED", "SUPERSEDED")
EVIDENCE = ("full_text", "snippet", "owner")
PARTS = ("basis", "aanvullend", "none")
FETCH = ("ok", "blocked", "failed")
PRACTICE_STATUSES = ("OWNER_CONFIRMED", "TO_CONFIRM")
VERDICTS = ("SUPPORTED", "OUTDATED", "CONTRADICTED", "UNSUPPORTED", "PRACTICE")

SOURCE_FIELDS = ("id", "title", "publisher", "tier", "url", "alt_url", "period", "fetched", "fetch",
                 "marker", "note")
CLAIM_FIELDS = ("id", "legacy", "statement", "topic", "payer", "product", "part", "period", "source",
                "locator", "quote", "status", "evidence", "verified", "recheck", "conflicts",
                "superseded_by", "searched", "note")
PRACTICE_FIELDS = ("id", "legacy", "fact", "topic", "period", "status", "confirmed", "recheck", "lead",
                   "lead_source", "note")
TABLE_FIELDS = ("year", "row", "insurer", "package", "cells")
CELL_FIELDS = ("text", "claims", "unknown")
SEARCH_FIELDS = ("date", "where", "query")

COLUMNS = (
    ("referral_supplementary", "verwijzing (aanvullend)"),
    ("referral_basic", "verwijzing of indicatie (basis)"),
    ("max_sessions", "maximum behandelingen"),
    ("psychosomatic_named", "psychosomatische fysiotherapie genoemd"),
    ("therapist_requirements", "eisen therapeut"),
    ("non_contracted", "vergoeding niet-gecontracteerd"),
    ("online", "online"),
    ("labels", "labels met dezelfde voorwaarden"),
)
COLUMN_KEYS = tuple(k for k, _ in COLUMNS)

# Absolute or hedging words a statement may only use when its quote uses them too.
ABSOLUTE_WORDS = (
    ("altijd", r"altijd"), ("nooit", r"nooit"), ("alle", r"alle"), ("elke", r"elke"),
    ("iedere", r"iedere?"), ("geen enkele", r"geen\s+enkele?"), ("meestal", r"meestal"),
    ("doorgaans", r"doorgaans"), ("vrijwel", r"vrijwel"), ("standaard", r"standaard"),
    ("volledig", r"volledige?"), ("gegarandeerd", r"gegarandeerde?"),
)
ABSOLUTE_RES = [(w, re.compile(r"(?<![\w-])" + p + r"(?![\w-])", re.IGNORECASE)) for w, p in ABSOLUTE_WORDS]

RE_CLAIM_ID = re.compile(r"^C-\d{4}$")
RE_SOURCE_ID = re.compile(r"^S-\d{3}$")
RE_PRACTICE_ID = re.compile(r"^P-\d{3}$")
RE_LEGACY = re.compile(r"^G[1-6]-\d{2}$")
RE_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
RE_PERIOD = re.compile(r"^(\d{4}|\d{4}-\d{2}-\d{2}/(\d{4}-\d{2}-\d{2})?|undated)$")
RE_REF = re.compile(r"(?<![\w-])(C-\d{4}|S-\d{3}|P-\d{3}|OV-\d{2}|G[1-6]-\d{2})(?![\w-])")
RE_OV_HEADING = re.compile(r"^#{2,4}\s+(OV-\d{2})\b", re.MULTILINE)
RE_QUEUE_ITEM = re.compile(r"^- \*\*(Q-\d{3})\*\*", re.MULTILINE)
RE_IN_YEAR = re.compile(r"(?<![\w-])in (20\d{2})(?!\d)", re.IGNORECASE)
RE_HEADING = re.compile(r"^(#{1,6})\s+(.*\S)\s*$")
RE_YEAR = re.compile(r"(?<!\d)20\d{2}(?!\d)")
RE_BULLET = re.compile(r"^\s*[-*]\s+\S")
RE_ENDS_IN_IDS = re.compile(
    r"[\[(]\s*(?:(?:C-\d{4}|P-\d{3}|OV-\d{2}|S-\d{3})[\s,;]*)+[\])][.;:]?\s*$")


# ----------------------------------------------------------------------------- helpers

def today():
    return dt.date.today()


def parse_date(value):
    try:
        return dt.date.fromisoformat(value)
    except (TypeError, ValueError):
        return None


def period_bounds(period):
    """Return (start, end) dates for a period string; end None = open; None for undated/invalid."""
    if not isinstance(period, str) or not RE_PERIOD.match(period) or period == "undated":
        return None
    if re.fullmatch(r"\d{4}", period):
        y = int(period)
        return dt.date(y, 1, 1), dt.date(y, 12, 31)
    start_s, end_s = period.split("/")
    start = parse_date(start_s)
    end = parse_date(end_s) if end_s else None
    if start is None or (end_s and end is None):
        return None
    if end is not None and end < start:
        return None
    return start, end


def period_within(inner, outer):
    """True if period `inner` lies entirely inside period `outer`."""
    a, b = period_bounds(inner), period_bounds(outer)
    if a is None or b is None:
        return False
    if a[0] < b[0]:
        return False
    if b[1] is None:
        return True
    return a[1] is not None and a[1] <= b[1]


def period_covers_year(period, year):
    b = period_bounds(period)
    if b is None:
        return False
    ys, ye = dt.date(year, 1, 1), dt.date(year, 12, 31)
    return b[0] <= ye and (b[1] is None or b[1] >= ys)


def read_jsonl(path, failures=None):
    """Read a JSONL file; return list of (line_no, record). Report unparseable lines to failures."""
    out = []
    if not path.exists():
        return out
    for no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            if failures is not None:
                failures.append(f"{rel(path)}:{no}: empty line")
            continue
        try:
            rec = json.loads(line)
        except json.JSONDecodeError as exc:
            if failures is not None:
                failures.append(f"{rel(path)}:{no}: unparseable line ({exc.msg})")
            continue
        if not isinstance(rec, dict):
            if failures is not None:
                failures.append(f"{rel(path)}:{no}: line is not a JSON object")
            continue
        out.append((no, rec))
    return out


def write_jsonl(path, records):
    text = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records)
    path.write_text(text, encoding="utf-8")


def rel(path):
    try:
        return str(Path(path).resolve().relative_to(ROOT))
    except ValueError:
        return str(path)


def claim_files():
    return sorted(CLAIMS_DIR.glob("*.jsonl"))


def load_all(failures=None):
    sources = {}
    for no, rec in read_jsonl(SOURCES_FILE, failures):
        sources.setdefault(rec.get("id"), (SOURCES_FILE, no, rec))
    claims = {}
    claim_list = []
    for path in claim_files():
        for no, rec in read_jsonl(path, failures):
            claim_list.append((path, no, rec))
            claims.setdefault(rec.get("id"), (path, no, rec))
    practice = {}
    practice_list = []
    for no, rec in read_jsonl(PRACTICE_FILE, failures):
        practice_list.append((PRACTICE_FILE, no, rec))
        practice.setdefault(rec.get("id"), (PRACTICE_FILE, no, rec))
    table = read_jsonl(TABLE_FILE, failures)
    return sources, claims, claim_list, practice, practice_list, table


def open_question_ids():
    if not OPEN_QUESTIONS.exists():
        return set()
    return set(RE_OV_HEADING.findall(OPEN_QUESTIONS.read_text(encoding="utf-8")))


def is_publishable(claim, on=None, year=None):
    on = on or today()
    if claim.get("status") != "CONFIRMED" or claim.get("evidence") not in ("full_text", "owner"):
        return False
    rc = parse_date(claim.get("recheck"))
    if rc is None or rc < on:
        return False
    if year is not None and not period_covers_year(claim.get("period"), year):
        return False
    return True


def is_expired_only(claim, on=None, year=None):
    """CONFIRMED and otherwise publishable, but past its recheck date: it needs re-verification."""
    on = on or today()
    if claim.get("status") != "CONFIRMED" or claim.get("evidence") not in ("full_text", "owner"):
        return False
    if year is not None and not period_covers_year(claim.get("period"), year):
        return False
    rc = parse_date(claim.get("recheck"))
    return rc is not None and rc < on


def practice_usable(rec, on=None):
    on = on or today()
    rc = parse_date(rec.get("recheck"))
    return rec.get("status") == "OWNER_CONFIRMED" and rc is not None and rc >= on


def is_law_url(url):
    return isinstance(url, str) and ("repository.officiele-overheidspublicaties.nl/bwb" in url
                                     or "wetten.overheid.nl" in url)


def default_recheck(kind, verified, tier=None, url=None):
    """Default recheck intervals from LOOP.md."""
    if kind == "notfound":
        days = 30
    elif kind == "owner":
        days = 180
    elif is_law_url(url):
        days = 365  # backstop; a new BWB version label triggers a recheck earlier
    elif tier == 1:
        days = 90
    elif tier == 2:
        days = 30 if verified.month in (10, 11, 12, 1) else 90
    elif tier == 3:
        is_doc = isinstance(url, str) and re.search(r"\.pdf($|[?#])", url, re.IGNORECASE)
        days = 90 if is_doc else 30
    else:
        days = 30
    return verified + dt.timedelta(days=days)


# ----------------------------------------------------------------------------- text helpers

class _Stripper(html.parser.HTMLParser):
    SKIP = {"script", "style", "noscript", "svg", "template", "head", "iframe", "object", "canvas"}
    BLOCK = {"p", "div", "br", "li", "ul", "ol", "h1", "h2", "h3", "h4", "h5", "h6", "tr", "table",
             "section", "article", "header", "footer", "nav", "aside", "main", "blockquote", "dd",
             "dt", "dl", "pre", "hr", "td", "th", "figcaption", "form", "details", "summary",
             "caption", "thead", "tbody", "label", "button", "option"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out = []
        self.skip = []

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self.skip.append(tag)
        elif tag in self.BLOCK and not self.skip:
            self.out.append("\n")

    def handle_endtag(self, tag):
        if self.skip and tag == self.skip[-1]:
            self.skip.pop()
        elif tag in self.BLOCK and not self.skip:
            self.out.append("\n")

    def handle_startendtag(self, tag, attrs):
        if tag in self.BLOCK and not self.skip:
            self.out.append("\n")

    def handle_data(self, data):
        if not self.skip:
            self.out.append(data)


def html_to_text(raw):
    parser = _Stripper()
    parser.feed(raw)
    parser.close()
    text = "".join(parser.out)
    return tidy_lines(text)


def xml_to_text(raw):
    text = re.sub(r"<[^>]+>", "\n", raw)
    return tidy_lines(html.unescape(text))


def tidy_lines(text):
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\u00a0", " ").replace("\u00ad", "")
    lines = [re.sub(r"[ \t\f\v]+", " ", ln).strip() for ln in text.split("\n")]
    out, blank = [], False
    for ln in lines:
        if ln:
            out.append(ln)
            blank = False
        elif not blank and out:
            out.append("")
            blank = True
    return "\n".join(out).strip() + "\n"


def normalise(text):
    """Normalisation used for markers and quote matching."""
    text = unicodedata.normalize("NFKC", text)
    text = text.replace("\u00ad", "")
    for a, b in (("\u2018", "'"), ("\u2019", "'"), ("\u201c", '"'), ("\u201d", '"'), ("\u201e", '"'),
                 ("\u2013", "-"), ("\u2014", "-"), ("\u2212", "-"), ("\u2022", " "), ("\u00a0", " ")):
        text = text.replace(a, b)
    return re.sub(r"\s+", " ", text).strip()


def marker_of(text):
    return hashlib.sha256(normalise(text).encode("utf-8")).hexdigest()[:12]


# ----------------------------------------------------------------------------- validate

def check_fields(rec, fields, where, failures):
    keys = set(rec)
    for f in fields:
        if f not in keys:
            failures.append(f"{where}: missing field '{f}'")
    for k in keys - set(fields):
        failures.append(f"{where}: unknown field '{k}'")


def is_str(v):
    return isinstance(v, str) and v.strip() != ""


def opt_str(v):
    return v is None or is_str(v)


def statement_without_names(statement, *names):
    s = statement
    for name in names:
        if is_str(name):
            s = re.sub(re.escape(name), " ", s, flags=re.IGNORECASE)
    return s


def validate_sources(sources_rows, failures):
    seen = set()
    for no, s in sources_rows:
        where = f"data/sources.jsonl:{no} {s.get('id')}"
        check_fields(s, SOURCE_FIELDS, where, failures)
        sid = s.get("id")
        if not isinstance(sid, str) or not RE_SOURCE_ID.match(sid):
            failures.append(f"{where}: invalid id")
        elif sid in seen:
            failures.append(f"{where}: duplicate id")
        seen.add(sid)
        for f in ("title", "publisher", "url"):
            if not is_str(s.get(f)):
                failures.append(f"{where}: invalid {f}")
        if is_str(s.get("url")) and not s["url"].startswith(("http://", "https://")):
            failures.append(f"{where}: url is not http(s)")
        if s.get("tier") not in (1, 2, 3, 4):
            failures.append(f"{where}: tier must be 1, 2, 3 or 4")
        if not (s.get("alt_url") is None or (is_str(s.get("alt_url")) and s["alt_url"].startswith("http"))):
            failures.append(f"{where}: invalid alt_url")
        if not (isinstance(s.get("period"), str) and RE_PERIOD.match(s["period"])
                and (s["period"] == "undated" or period_bounds(s["period"]))):
            failures.append(f"{where}: invalid period '{s.get('period')}'")
        fd = s.get("fetched")
        if fd is not None and (parse_date(fd) is None or parse_date(fd) > today()):
            failures.append(f"{where}: invalid fetched date '{fd}'")
        if s.get("fetch") not in FETCH and s.get("fetch") is not None:
            failures.append(f"{where}: fetch must be ok, blocked or failed")
        if s.get("fetch") is not None and fd is None:
            failures.append(f"{where}: fetch status without fetched date")
        mk = s.get("marker")
        if mk is not None:
            if is_law_url(s.get("url")):
                if not (isinstance(mk, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}_\d+", mk)):
                    failures.append(f"{where}: BWB marker must be a version label like 2026-07-01_0")
            elif not (isinstance(mk, str) and re.fullmatch(r"[0-9a-f]{12}", mk)):
                failures.append(f"{where}: marker must be 12 hex characters")
        if s.get("fetch") == "ok" and mk is None:
            failures.append(f"{where}: fetch ok without marker")
        if not opt_str(s.get("note")):
            failures.append(f"{where}: invalid note")


def validate_claims(claim_list, sources, failures):
    seen, legacy_seen = {}, {}
    ids = {rec.get("id") for _, _, rec in claim_list}
    t = today()
    for path, no, c in claim_list:
        cid = c.get("id")
        where = f"{rel(path)}:{no} {cid}"
        check_fields(c, CLAIM_FIELDS, where, failures)
        if not isinstance(cid, str) or not RE_CLAIM_ID.match(cid):
            failures.append(f"{where}: invalid id (placeholders need `kb.py assign-ids`)")
        elif cid in seen:
            failures.append(f"{where}: duplicate id (also {seen[cid]})")
        else:
            seen[cid] = f"{rel(path)}:{no}"
        leg = c.get("legacy")
        if leg is not None:
            if not (isinstance(leg, str) and RE_LEGACY.match(leg)):
                failures.append(f"{where}: invalid legacy '{leg}'")
            elif leg in legacy_seen:
                failures.append(f"{where}: legacy {leg} also used by {legacy_seen[leg]}")
            else:
                legacy_seen[leg] = cid
        if not is_str(c.get("statement")):
            failures.append(f"{where}: invalid statement")
        if c.get("topic") not in TOPICS:
            failures.append(f"{where}: unknown topic '{c.get('topic')}'")
        if not is_str(c.get("payer")):
            failures.append(f"{where}: invalid payer")
        if not opt_str(c.get("product")):
            failures.append(f"{where}: invalid product")
        if c.get("part") not in PARTS:
            failures.append(f"{where}: part must be basis, aanvullend or none")
        period = c.get("period")
        if not (isinstance(period, str) and RE_PERIOD.match(period)
                and (period == "undated" or period_bounds(period))):
            failures.append(f"{where}: invalid period '{period}'")
        status = c.get("status")
        if status not in STATUSES:
            failures.append(f"{where}: invalid status '{status}'")
        if c.get("evidence") not in EVIDENCE:
            failures.append(f"{where}: invalid evidence '{c.get('evidence')}'")
        src = c.get("source")
        if src is None:
            if status != "NOT_FOUND":
                failures.append(f"{where}: source missing (only NOT_FOUND may have none)")
        elif src not in sources:
            failures.append(f"{where}: unknown source {src}")
        if not opt_str(c.get("locator")):
            failures.append(f"{where}: invalid locator")
        quote = c.get("quote")
        if not opt_str(quote):
            failures.append(f"{where}: invalid quote")
        elif quote is not None and len(quote.split()) > 50:
            failures.append(f"{where}: quote has {len(quote.split())} words (max 50)")
        vd, rc = parse_date(c.get("verified")), parse_date(c.get("recheck"))
        if c.get("verified") is not None and (vd is None or vd > t):
            failures.append(f"{where}: invalid verified date '{c.get('verified')}'")
        if rc is None:
            failures.append(f"{where}: invalid recheck date '{c.get('recheck')}'")
        elif vd is not None and rc < vd:
            failures.append(f"{where}: recheck before verified")
        conflicts = c.get("conflicts")
        if not isinstance(conflicts, list) or not all(isinstance(x, str) for x in conflicts):
            failures.append(f"{where}: conflicts must be a list of claim IDs")
            conflicts = []
        for x in conflicts:
            if x not in ids:
                failures.append(f"{where}: conflicts names unknown claim {x}")
            elif x == cid:
                failures.append(f"{where}: claim conflicts with itself")
        sb = c.get("superseded_by")
        if sb is not None and sb not in ids:
            failures.append(f"{where}: superseded_by names unknown claim {sb}")
        if status == "SUPERSEDED" and sb is None:
            failures.append(f"{where}: SUPERSEDED without superseded_by")
        if sb is not None and status != "SUPERSEDED":
            failures.append(f"{where}: superseded_by set but status is {status}")
        searched = c.get("searched")
        if searched is not None:
            if not isinstance(searched, list):
                failures.append(f"{where}: searched must be a list")
            else:
                for i, item in enumerate(searched):
                    if not isinstance(item, dict) or set(item) != set(SEARCH_FIELDS):
                        failures.append(f"{where}: searched[{i}] needs exactly {', '.join(SEARCH_FIELDS)}")
                    elif parse_date(item.get("date")) is None or not is_str(item.get("where")) \
                            or not opt_str(item.get("query")):
                        failures.append(f"{where}: searched[{i}] has an invalid value")
        if status == "NOT_FOUND" and not searched:
            failures.append(f"{where}: NOT_FOUND without searched")
        if status == "REJECTED" and not is_str(c.get("note")):
            failures.append(f"{where}: REJECTED without a note saying why")
        if not opt_str(c.get("note")):
            failures.append(f"{where}: invalid note")
        if c.get("evidence") == "full_text":
            if c.get("verified") is None:
                failures.append(f"{where}: evidence full_text without verified date")
            s = sources.get(src)
            if s and s[2].get("marker") is None:
                failures.append(f"{where}: evidence full_text but source {src} was never fetched (no marker)")
        if status == "CONFIRMED":
            if not is_str(quote):
                failures.append(f"{where}: CONFIRMED without quote")
            if not is_str(c.get("locator")):
                failures.append(f"{where}: CONFIRMED without locator")
            if period == "undated" or period_bounds(period) is None:
                failures.append(f"{where}: CONFIRMED without a dated period")
            if c.get("verified") is None:
                failures.append(f"{where}: CONFIRMED without verified date")
            s = sources.get(src)
            if s:
                srec = s[2]
                if srec.get("tier") == 4:
                    failures.append(f"{where}: CONFIRMED on a tier-4 source {src} (leads are never cited)")
                if srec.get("period") == "undated":
                    failures.append(f"{where}: CONFIRMED on undated source {src} (WEAK at most)")
                elif period_bounds(period) and not period_within(period, srec.get("period")):
                    failures.append(f"{where}: period {period} is not within source {src} period "
                                    f"{srec.get('period')} (a source for year N confirms only year N)")
        # absolute and hedging words
        if is_str(c.get("statement")):
            stmt = statement_without_names(c["statement"], c.get("payer"), c.get("product"))
            q = quote or ""
            for word, rx in ABSOLUTE_RES:
                if rx.search(stmt) and not rx.search(q):
                    failures.append(f"{where}: statement uses '{word}' but its quote does not")
    # conflicts are recorded on both claims
    by_id = {rec.get("id"): rec for _, _, rec in claim_list}
    for path, no, c in claim_list:
        for x in c.get("conflicts") or []:
            other = by_id.get(x)
            if other is not None and c.get("id") not in (other.get("conflicts") or []):
                failures.append(f"{rel(path)}:{no} {c.get('id')}: conflict with {x} is not recorded on {x}")
    return legacy_seen


def validate_practice(practice_list, sources, failures, legacy_seen):
    seen = set()
    for path, no, p in practice_list:
        pid = p.get("id")
        where = f"{rel(path)}:{no} {pid}"
        check_fields(p, PRACTICE_FIELDS, where, failures)
        if not isinstance(pid, str) or not RE_PRACTICE_ID.match(pid):
            failures.append(f"{where}: invalid id")
        elif pid in seen:
            failures.append(f"{where}: duplicate id")
        seen.add(pid)
        leg = p.get("legacy")
        if leg is not None:
            if not (isinstance(leg, str) and RE_LEGACY.match(leg)):
                failures.append(f"{where}: invalid legacy")
            elif leg in legacy_seen:
                failures.append(f"{where}: legacy {leg} also used by {legacy_seen[leg]}")
            else:
                legacy_seen[leg] = pid
        if not is_str(p.get("fact")):
            failures.append(f"{where}: invalid fact")
        if p.get("topic") is not None and p.get("topic") not in TOPICS:
            failures.append(f"{where}: unknown topic")
        per = p.get("period")
        if not (isinstance(per, str) and RE_PERIOD.match(per) and (per == "undated" or period_bounds(per))):
            failures.append(f"{where}: invalid period")
        st = p.get("status")
        if st not in PRACTICE_STATUSES:
            failures.append(f"{where}: status must be OWNER_CONFIRMED or TO_CONFIRM")
        if st == "OWNER_CONFIRMED":
            if parse_date(p.get("confirmed")) is None:
                failures.append(f"{where}: OWNER_CONFIRMED without confirmed date")
            if parse_date(p.get("recheck")) is None:
                failures.append(f"{where}: OWNER_CONFIRMED without recheck date")
        else:
            if p.get("confirmed") is not None:
                failures.append(f"{where}: TO_CONFIRM with a confirmed date")
            if p.get("recheck") is not None and parse_date(p.get("recheck")) is None:
                failures.append(f"{where}: invalid recheck date")
        if not opt_str(p.get("lead")) or not opt_str(p.get("note")):
            failures.append(f"{where}: invalid lead or note")
        ls = p.get("lead_source")
        if ls is not None and ls not in sources:
            failures.append(f"{where}: unknown lead_source {ls}")


def validate_table(table_rows, claims, failures, ovs, on):
    for no, row in table_rows:
        where = f"data/table.jsonl:{no} {row.get('row')}"
        check_fields(row, TABLE_FIELDS, where, failures)
        if not isinstance(row.get("year"), int):
            failures.append(f"{where}: year must be an integer")
            continue
        if not is_str(row.get("row")) or not is_str(row.get("insurer")) or not opt_str(row.get("package")):
            failures.append(f"{where}: invalid row, insurer or package")
        cells = row.get("cells")
        if not isinstance(cells, dict):
            failures.append(f"{where}: cells must be an object")
            continue
        for key in COLUMN_KEYS:
            if key not in cells:
                failures.append(f"{where}: missing cell '{key}'")
        for key, cell in cells.items():
            cw = f"{where} [{key}]"
            if key not in COLUMN_KEYS:
                failures.append(f"{cw}: unknown column")
                continue
            if not isinstance(cell, dict):
                failures.append(f"{cw}: cell must be an object")
                continue
            check_fields(cell, CELL_FIELDS, cw, failures)
            refs = cell.get("claims") or []
            if not isinstance(refs, list):
                failures.append(f"{cw}: claims must be a list")
                refs = []
            for r in refs:
                if r not in claims:
                    failures.append(f"{cw}: unknown claim {r}")
            if refs and not is_str(cell.get("text")):
                failures.append(f"{cw}: claims without text")
            unk = cell.get("unknown")
            if unk is not None:
                if re.fullmatch(r"OV-\d{2}", str(unk)):
                    if unk not in ovs:
                        failures.append(f"{cw}: unknown open question {unk}")
                elif unk in claims:
                    if claims[unk][2].get("status") != "NOT_FOUND":
                        failures.append(f"{cw}: 'unknown' must name a NOT_FOUND claim or an open question")
                else:
                    failures.append(f"{cw}: unknown reference {unk}")
            known_refs = [r for r in refs if r in claims]
            filled = known_refs and all(is_publishable(claims[r][2], on, row["year"]) for r in known_refs)
            expired = known_refs and not filled and all(
                is_publishable(claims[r][2], on, row["year"]) or is_expired_only(claims[r][2], on, row["year"])
                for r in known_refs)
            if not filled and not expired and unk is None:
                failures.append(f"{cw}: shows 'onbekend' but links no NOT_FOUND claim or open question")


def section_kind(heading_text):
    h = heading_text.lower()
    if "onzeker" in h:
        return "onzeker"
    if "feiten" in h:
        return "feiten"
    if "wat dit betekent" in h:
        return "betekent"
    return "other"


def validate_view_refs(path, text, known, failures):
    for ref in sorted(set(RE_REF.findall(text))):
        if ref not in known:
            failures.append(f"{rel(path)}: cites unknown ID {ref}")


def validate_topic_view(path, text, claims, practice, failures, on):
    kind = "other"
    year = None  # the year a period heading (level 1 or 2) names, e.g. "## 2027"; None for "## Eerdere jaren"
    for no, line in enumerate(text.splitlines(), 1):
        m = RE_HEADING.match(line)
        if m:
            if len(m.group(1)) <= 2:
                ym = RE_YEAR.search(m.group(2))
                year = int(ym.group(0)) if ym else None
            kind = section_kind(m.group(2))
            continue
        ids = RE_REF.findall(line)
        if kind != "onzeker":
            for ref in ids:
                if ref.startswith("C-") and ref in claims and not is_publishable(claims[ref][2], on, year):
                    c = claims[ref][2]
                    span = f" for {year}" if year else ""
                    failures.append(f"{rel(path)}:{no}: {ref} cited outside 'Onzeker of tegenstrijdig' but not "
                                    f"publishable{span} ({c.get('status')}, {c.get('evidence')}, period "
                                    f"{c.get('period')}, recheck {c.get('recheck')})")
                if ref.startswith("P-") and ref in practice and not practice_usable(practice[ref][2], on):
                    failures.append(f"{rel(path)}:{no}: {ref} cited outside 'Onzeker of tegenstrijdig' but not "
                                    f"OWNER_CONFIRMED and current")
                if ref.startswith("OV-"):
                    failures.append(f"{rel(path)}:{no}: open question {ref} cited outside 'Onzeker of tegenstrijdig'")
        if RE_BULLET.match(line) and kind in ("feiten", "onzeker"):
            if not RE_ENDS_IN_IDS.search(line):
                failures.append(f"{rel(path)}:{no}: bullet in '{kind}' does not end in claim IDs")
            elif kind == "feiten" and not re.search(r"(?<![\w-])(C-\d{4}|P-\d{3})(?![\w-])", line):
                failures.append(f"{rel(path)}:{no}: Feiten bullet without a claim ID")


def validate_site_audit(path, text, claims, practice, failures, on):
    entries = re.split(r"^(?=## )", text, flags=re.MULTILINE)
    for entry in entries:
        if not entry.startswith("## "):
            continue
        title = entry.splitlines()[0][3:].strip()
        if not re.match(r"Z-\d{2,3}\b", title):
            continue  # not an audit entry
        where = f"{rel(path)} {title.split()[0]}"
        if not re.search(r"^> ", entry, re.MULTILINE):
            failures.append(f"{where}: no quoted site sentence")
        m = re.search(r"^- Oordeel:\s*([A-Z]+)", entry, re.MULTILINE)
        if not m or m.group(1) not in VERDICTS:
            failures.append(f"{where}: missing or invalid 'Oordeel'")
            continue
        verdict = m.group(1)
        ob = re.search(r"^- Onderbouwing:(.*)$", entry, re.MULTILINE)
        support_ids = RE_REF.findall(ob.group(1)) if ob else []
        if not ob:
            failures.append(f"{where}: missing 'Onderbouwing'")
        if verdict == "SUPPORTED":
            cids = [r for r in support_ids if r.startswith("C-")]
            if not cids:
                failures.append(f"{where}: SUPPORTED without claim IDs")
            for r in cids:
                if r in claims and not is_publishable(claims[r][2], on):
                    failures.append(f"{where}: SUPPORTED rests on {r}, which is not publishable")
        if verdict == "PRACTICE" and not any(r.startswith("P-") for r in support_ids):
            failures.append(f"{where}: PRACTICE without a practice fact (P-xxx)")
        vm = re.search(r"^- Voorstel:(.*)$", entry, re.MULTILINE)
        if verdict != "SUPPORTED":
            if not vm:
                failures.append(f"{where}: {verdict} without 'Voorstel'")
                continue
            proposal = vm.group(1).strip()
            ids = RE_REF.findall(proposal)
            if not ids and not re.match(r"(?i)schrappen\b", proposal):
                failures.append(f"{where}: Voorstel cites no claim IDs (or write 'Schrappen ...')")
            years = set(RE_IN_YEAR.findall(RE_REF.sub(" ", proposal)))
            year = int(years.pop()) if len(years) == 1 else None
            for r in ids:
                if r.startswith("C-") and r in claims and not is_publishable(claims[r][2], on):
                    c = claims[r][2]
                    failures.append(f"{where}: Voorstel cites {r}, not publishable ({c.get('status')}, "
                                    f"{c.get('evidence')}, recheck {c.get('recheck')})")
                elif r.startswith("C-") and r in claims and year and not is_publishable(claims[r][2], on, year):
                    failures.append(f"{where}: Voorstel says 'in {year}' but cites {r}, not publishable for "
                                    f"{year} (period {claims[r][2].get('period')})")
                if r.startswith("P-") and r in practice and not practice_usable(practice[r][2], on):
                    failures.append(f"{where}: Voorstel cites {r}, not OWNER_CONFIRMED")
                if r.startswith("OV-"):
                    failures.append(f"{where}: Voorstel cites open question {r}")


def queue_ids():
    if not QUEUE_FILE.exists():
        return set()
    return set(RE_QUEUE_ITEM.findall(QUEUE_FILE.read_text(encoding="utf-8")))


def validate_queue(failures):
    """QUEUE.md keeps its three sections, and every item ID (Q-001 ...) appears once."""
    if not QUEUE_FILE.exists():
        failures.append("QUEUE.md: missing")
        return
    text = QUEUE_FILE.read_text(encoding="utf-8")
    for heading in QUEUE_SECTIONS:
        if not re.search(r"^" + re.escape(heading) + r"\s*$", text, re.MULTILINE):
            failures.append(f"QUEUE.md: section '{heading[3:]}' missing")
    seen = {}
    for q in RE_QUEUE_ITEM.findall(text):
        seen[q] = seen.get(q, 0) + 1
    for q, n in sorted(seen.items()):
        if n > 1:
            failures.append(f"QUEUE.md: {q} appears {n} times (an item ID is used once and never reused)")


def ids_at_rev(rev):
    """IDs of sources, claims, practice facts, open questions and queue items at a git revision."""
    def git(*args):
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
    res = git("ls-tree", "-r", "--name-only", rev, "--", "data", "views/open-vragen.md", "QUEUE.md")
    if res.returncode != 0:
        raise RuntimeError(res.stderr.strip() or f"cannot read revision {rev}")
    ids = set()
    for name in res.stdout.split():
        show = git("show", f"{rev}:{name}")
        if show.returncode != 0:
            continue
        if name.endswith(".jsonl") and name != "data/table.jsonl":
            for line in show.stdout.splitlines():
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if isinstance(rec, dict) and isinstance(rec.get("id"), str):
                    ids.add(rec["id"])
        elif name.endswith("open-vragen.md"):
            ids.update(RE_OV_HEADING.findall(show.stdout))
        elif name == "QUEUE.md":
            ids.update(RE_QUEUE_ITEM.findall(show.stdout))
    return ids


def cmd_validate(args):
    failures = []
    on = today()
    sources_rows = read_jsonl(SOURCES_FILE, failures)
    has_data = bool(claim_files())
    if has_data and not SOURCES_FILE.exists():
        failures.append("data/sources.jsonl: missing")
    sources, claims, claim_list, practice, practice_list, table = load_all(None)
    validate_sources(sources_rows, failures)
    for path in claim_files():
        read_jsonl(path, failures)
    legacy_seen = validate_claims(claim_list, sources, failures)
    read_jsonl(PRACTICE_FILE, failures)
    validate_practice(practice_list, sources, failures, legacy_seen)
    read_jsonl(TABLE_FILE, failures)
    ovs = open_question_ids()
    validate_table(table, claims, failures, ovs, on)
    validate_queue(failures)

    # every legacy ID of the seed report exists (once migration has created claim files)
    if has_data and SEED_REPORT.exists():
        seed_ids = set(re.findall(r"G[1-6]-\d{2}", SEED_REPORT.read_text(encoding="utf-8")))
        for leg in sorted(seed_ids - set(legacy_seen)):
            failures.append(f"seed: legacy ID {leg} from the report has no claim or practice record")

    known = set(claims) | set(sources) | set(practice) | ovs | set(legacy_seen)
    # views and site audits
    for path in sorted(VIEWS.rglob("*.md")) + sorted(SITE.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        validate_view_refs(path, text, known, failures)
        if path.is_relative_to(VIEWS) and len(text) > VIEW_BUDGET:
            failures.append(f"{rel(path)}: {len(text)} characters, over the {VIEW_BUDGET} budget")
        if path.parent == TOPIC_VIEWS or path == KALENDER:
            validate_topic_view(path, text, claims, practice, failures, on)
        if path.parent == SITE and path.name != "README.md":
            validate_site_audit(path, text, claims, practice, failures, on)
    # generated files
    for out_path, content in generated_outputs(on).items():
        if not out_path.exists():
            failures.append(f"{rel(out_path)}: missing; run `python3 tools/kb.py build`")
        elif out_path.read_text(encoding="utf-8") != content:
            failures.append(f"{rel(out_path)}: out of date; run `python3 tools/kb.py build`")
    if args.base:
        try:
            before = ids_at_rev(args.base)
        except RuntimeError as exc:
            failures.append(f"--base {args.base}: {exc}")
            before = set()
        now = set(claims) | set(sources) | set(practice) | ovs | queue_ids()
        for missing in sorted(before - now):
            failures.append(f"ID {missing} exists at {args.base} but is missing now (records are never deleted)")

    for f in failures:
        print(f)
    if failures:
        print(f"FAIL: {len(failures)} failure(s)", file=sys.stderr)
        return 1
    print(f"OK: {len(sources)} sources, {len(claims)} claims, {len(practice)} practice facts, "
          f"{len(table)} table rows", file=sys.stderr)
    return 0


# ----------------------------------------------------------------------------- build

def md_cell(text):
    return text.replace("|", "\\|").replace("\n", " ").strip()


def table_page_path(year, n):
    return VIEWS / (f"verzekeraars-{year}.md" if n == 1 else f"verzekeraars-{year}-{n}.md")


def render_table_row(number, row, claims, on, year):
    """One table row; returns (line, filled cells, unknown cells)."""
    label = row["insurer"] + (f" — {row['package']}" if row.get("package") else "")
    cells = []
    filled = unknown = 0
    for key in COLUMN_KEYS:
        cell = row["cells"].get(key) or {}
        refs = [r for r in (cell.get("claims") or []) if r in claims]
        if refs and all(is_publishable(claims[r][2], on, year) for r in refs):
            cells.append(f"{md_cell(cell.get('text') or '')} ({', '.join(refs)})")
            filled += 1
        else:
            unk = cell.get("unknown")
            stale = [r for r in refs if is_expired_only(claims[r][2], on, year)]
            if stale and all(is_publishable(claims[r][2], on, year) or r in stale for r in refs):
                cells.append(f"onbekend (herbevestigen: {', '.join(stale)})")
            elif unk and unk.startswith("OV-"):
                cells.append(f"onbekend ([{unk}](open-vragen.md))")
            elif unk:
                cells.append(f"onbekend ({unk})")
            else:
                cells.append("onbekend")
            unknown += 1
    return f"| {number} | {md_cell(label)} | " + " | ".join(cells) + " |", filled, unknown


def render_table_pages(year, rows, claims, on, existing_pages=1):
    """The insurer table of a year as pages, each within VIEW_BUDGET: verzekeraars-<year>.md, then
    verzekeraars-<year>-2.md and so on. Rows are numbered across pages (column Nr). A page file that
    exists but is no longer needed gets a short notice, so no generated file goes stale."""
    intro = [
        "Gegenereerd door `python3 tools/kb.py build` uit `data/table.jsonl` en de claims. Niet met de hand "
        "bewerken.",
        "",
        f"Een cel toont alleen publiceerbare claims: CONFIRMED, gelezen in de volledige tekst (of van de eigenaar), "
        f"geldig voor {year} en niet over de recheckdatum. Anders staat er `onbekend`, met de NOT_FOUND-claim of "
        "de open vraag (OV) die het gat beschrijft, of met `herbevestigen` en de claim die opnieuw gecontroleerd "
        "moet worden. Die cellen zijn de werkvoorraad.",
    ]
    head = ["| Nr | Verzekeraar / pakket | " + " | ".join(h for _, h in COLUMNS) + " |",
            "|" + "---|" * (len(COLUMNS) + 2)]
    rendered = [render_table_row(i, row, claims, on, year) for i, row in enumerate(rows, 1)]
    total_filled = sum(f for _, f, _ in rendered)
    total_unknown = sum(u for _, _, u in rendered)

    def nav(n, m):
        if m == 1:
            return []
        links = ", ".join(f"[deel {k}]({table_page_path(year, k).name})" for k in range(1, m + 1) if k != n)
        return ["", f"Deel {n} van {m}. Ook: {links}."]

    def page(n, m, lines_):
        title = f"# Verzekeraars en pakketten {year}" + (f", deel {n}" if m > 1 else "")
        filled = sum(f for _, f, _ in lines_)
        unknown = sum(u for _, _, u in lines_)
        foot = f"Gevuld: {filled} cellen. Onbekend: {unknown} cellen."
        if m > 1:
            foot += f" Hele tabel: {total_filled} gevuld, {total_unknown} onbekend."
        out = [title, ""] + intro + nav(n, m) + [""] + head + [line for line, _, _ in lines_] + ["", foot]
        return "\n".join(out) + "\n"

    # greedy split; reserve room for the navigation line of up to 9 pages
    pages, current = [], []
    for item in rendered:
        if current and len(page(9, 9, current + [item])) > VIEW_BUDGET:
            pages.append(current)
            current = []
        current.append(item)
    pages.append(current)
    m = len(pages)
    out = {table_page_path(year, n): page(n, m, lines_) for n, lines_ in enumerate(pages, 1)}
    for n in range(m + 1, existing_pages + 1):
        out[table_page_path(year, n)] = (
            f"# Verzekeraars en pakketten {year}, deel {n}\n\nGegenereerd door `python3 tools/kb.py build`. "
            f"Deze pagina is leeg: de tabel staat nu in {m} deel{'en' if m > 1 else ''}, vanaf "
            f"[deel 1]({table_page_path(year, 1).name}).\n")
    return out


def render_export(year, claims, sources, practice, on):
    out = []
    for cid in sorted(claims):
        c = claims[cid][2]
        if not is_publishable(c, on, year):
            continue
        s = sources.get(c.get("source"), (None, None, {}))[2]
        out.append({
            "id": cid, "statement": c["statement"], "topic": c["topic"], "payer": c["payer"],
            "product": c["product"], "part": c["part"], "period": c["period"], "source": c["source"],
            "source_title": s.get("title"), "source_url": s.get("url"), "locator": c["locator"],
            "quote": c["quote"], "verified": c["verified"], "recheck": c["recheck"],
        })
    prac = []
    for pid in sorted(practice):
        p = practice[pid][2]
        if practice_usable(p, on) and (p.get("period") == "undated" or period_covers_year(p.get("period"), year)):
            prac.append({k: p[k] for k in ("id", "fact", "topic", "period", "confirmed", "recheck")})
    doc = {
        "year": year,
        "generated_by": "python3 tools/kb.py build",
        "rule": "Alleen publiceerbare claims: status CONFIRMED, evidence full_text of owner, periode valt in het "
                "jaar, recheckdatum niet verstreken. Praktijkfeiten alleen als OWNER_CONFIRMED en niet verlopen.",
        "claims": out,
        "practice": prac,
    }
    return json.dumps(doc, ensure_ascii=False, indent=1) + "\n"


def generated_outputs(on):
    sources, claims, _, practice, _, table = load_all(None)
    years = sorted({row.get("year") for _, row in table if isinstance(row.get("year"), int)})
    outputs = {}
    for year in years:
        rows = [row for _, row in table if row.get("year") == year and isinstance(row.get("cells"), dict)]
        existing = [int(m.group(1)) for p in VIEWS.glob(f"verzekeraars-{year}-*.md")
                    if (m := re.fullmatch(rf"verzekeraars-{year}-(\d+)\.md", p.name))]
        outputs.update(render_table_pages(year, rows, claims, on, max(existing, default=1)))
    # exports: every table year, the current calendar year ("dit jaar"), and every year already exported,
    # so that no export file on disk goes stale
    export_years = set(years) | ({on.year} if claims else set())
    for path in EXPORT.glob("publiceerbaar-*.json"):
        m = re.fullmatch(r"publiceerbaar-(\d{4})\.json", path.name)
        if m:
            export_years.add(int(m.group(1)))
    for year in sorted(export_years):
        outputs[EXPORT / f"publiceerbaar-{year}.json"] = render_export(year, claims, sources, practice, on)
    return outputs


def cmd_build(args):
    on = today()
    outputs = generated_outputs(on)
    for path, content in outputs.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        old = path.read_text(encoding="utf-8") if path.exists() else None
        if old != content:
            path.write_text(content, encoding="utf-8")
            print(f"wrote {rel(path)}")
        else:
            print(f"unchanged {rel(path)}")
    if not outputs:
        print("no table rows in data/table.jsonl: nothing to build")
    return 0


# ----------------------------------------------------------------------------- changes since a revision

def git_run(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)


def records_at_rev(rev):
    """Claims, sources and practice facts (id -> record) at a git revision."""
    res = git_run("ls-tree", "-r", "--name-only", rev, "--", "data")
    if res.returncode != 0:
        raise RuntimeError(res.stderr.strip() or f"cannot read revision {rev}")
    out = {"claim": {}, "source": {}, "practice": {}}
    for name in res.stdout.split():
        if name.startswith("data/claims/") and name.endswith(".jsonl"):
            kind = "claim"
        elif name == "data/sources.jsonl":
            kind = "source"
        elif name == "data/practice.jsonl":
            kind = "practice"
        else:
            continue
        for line in git_run("show", f"{rev}:{name}").stdout.splitlines():
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(rec, dict) and isinstance(rec.get("id"), str):
                out[kind][rec["id"]] = rec
    return out


def views_at_rev(rev):
    res = git_run("ls-tree", "-r", "--name-only", rev, "--", "views")
    if res.returncode != 0:
        raise RuntimeError(res.stderr.strip() or f"cannot read revision {rev}")
    return {name: git_run("show", f"{rev}:{name}").stdout
            for name in res.stdout.split() if name.endswith(".md")}


def added_chars(old, new):
    """Characters in lines that are new or changed in `new` compared with `old`."""
    old_lines, new_lines = old.splitlines(), new.splitlines()
    sm = difflib.SequenceMatcher(None, old_lines, new_lines, autojunk=False)
    return sum(len(line) + 1 for tag, _, _, j1, j2 in sm.get_opcodes()
               if tag in ("replace", "insert") for line in new_lines[j1:j2])


def cmd_changes(args):
    try:
        before = records_at_rev(args.base)
        old_views = views_at_rev(args.base)
    except RuntimeError as exc:
        print(f"--base {args.base}: {exc}", file=sys.stderr)
        return 2
    sources, claims, _, practice, _, _ = load_all(None)
    now = {"claim": {k: v[2] for k, v in claims.items()},
           "source": {k: v[2] for k, v in sources.items()},
           "practice": {k: v[2] for k, v in practice.items()}}
    diff = {}
    for kind in ("claim", "source", "practice"):
        new_ids = sorted(i for i in now[kind] if isinstance(i, str) and i not in before[kind])
        changed = sorted(i for i in now[kind] if i in before[kind] and now[kind][i] != before[kind][i])
        diff[kind] = (new_ids, changed)
    if args.ids:
        for cid in sorted(diff["claim"][0] + diff["claim"][1]):
            print(cid)
        return 0
    view_chars = {}
    for path in sorted(VIEWS.rglob("*.md")):
        name = rel(path)
        if RE_GENERATED_VIEW.search(name):
            continue
        n = added_chars(old_views.get(name, ""), path.read_text(encoding="utf-8"))
        if n:
            view_chars[name] = n
    for kind, label in (("claim", "claims"), ("source", "sources"), ("practice", "practice facts")):
        new_ids, changed = diff[kind]
        print(f"{label} new ({len(new_ids)}): {' '.join(new_ids) or '-'}")
        print(f"{label} changed ({len(changed)}): {' '.join(changed) or '-'}")
    total_claims = len(diff["claim"][0]) + len(diff["claim"][1])
    total_view = sum(view_chars.values())
    for name, n in view_chars.items():
        print(f"view chars added: {name} {n}")
    print(f"total: {total_claims} claim records, {total_view} view characters (generated views exempt)")
    if args.check:
        over = []
        if total_claims > MAX_RUN_CLAIMS:
            over.append(f"{total_claims} claim records changed (bound {MAX_RUN_CLAIMS})")
        if total_view > MAX_RUN_VIEW_CHARS:
            over.append(f"{total_view} view characters added (bound {MAX_RUN_VIEW_CHARS})")
        for line in over:
            print(f"over the bound of one run: {line}")
        return 1 if over else 0
    return 0


# ----------------------------------------------------------------------------- stale, find, stats

def cmd_stale(args):
    on = parse_date(args.on) if args.on else today()
    if on is None:
        print("invalid --on date", file=sys.stderr)
        return 2
    sources, claims, claim_list, practice, practice_list, _ = load_all(None)
    print(f"# Stale on {on.isoformat()}")
    print("\n## Claims past recheck (not NOT_FOUND)")
    n = 0
    for path, _, c in sorted(claim_list, key=lambda x: (x[2].get("recheck") or "", x[2].get("id") or "")):
        rc = parse_date(c.get("recheck"))
        if c.get("status") in ("NOT_FOUND", "SUPERSEDED", "REJECTED"):
            continue
        if rc is None or rc < on:
            n += 1
            print(f"{c.get('id')}\t{c.get('status')}/{c.get('evidence')}\trecheck {c.get('recheck')}\t"
                  f"{c.get('source')}\t{rel(path)}")
    print(f"({n})")
    print("\n## NOT_FOUND records due again")
    n = 0
    for path, _, c in claim_list:
        rc = parse_date(c.get("recheck"))
        if c.get("status") == "NOT_FOUND" and (rc is None or rc <= on):
            n += 1
            print(f"{c.get('id')}\trecheck {c.get('recheck')}\t{c.get('topic')}\t{c.get('payer')}\t{rel(path)}")
    print(f"({n})")
    print("\n## Sources past their default recheck interval (by fetched date)")
    n = 0
    for sid in sorted(sources):
        s = sources[sid][2]
        fd = parse_date(s.get("fetched"))
        due = default_recheck("source", fd, s.get("tier"), s.get("url")) if fd else None
        if s.get("fetch") != "ok" or due is None or due < on:
            n += 1
            print(f"{sid}\tfetch {s.get('fetch')}\tfetched {s.get('fetched')}\tdue {due}\t{s.get('url')}")
    print(f"({n})")
    print("\n## Practice facts to confirm or past recheck")
    n = 0
    for _, _, p in practice_list:
        rc = parse_date(p.get("recheck"))
        if p.get("status") != "OWNER_CONFIRMED" or rc is None or rc < on:
            n += 1
            print(f"{p.get('id')}\t{p.get('status')}\trecheck {p.get('recheck')}\t{p.get('fact')[:90]}")
    print(f"({n})")
    return 0


def cmd_find(args):
    words = [w.lower() for w in args.words]
    _, _, claim_list, _, practice_list, _ = load_all(None)
    hits = 0
    for path, _, c in claim_list:
        hay = " ".join(str(c.get(k) or "") for k in ("statement", "quote", "payer", "product", "legacy")).lower()
        if all(w in hay for w in words):
            hits += 1
            print(f"{c.get('id')} [{c.get('status')}/{c.get('evidence')}] {c.get('payer')} | {c.get('period')} | "
                  f"{c.get('statement')}")
    for _, _, p in practice_list:
        hay = " ".join(str(p.get(k) or "") for k in ("fact", "lead", "legacy")).lower()
        if all(w in hay for w in words):
            hits += 1
            print(f"{p.get('id')} [{p.get('status')}] praktijk | {p.get('period')} | {p.get('fact')}")
    if not hits:
        print("no match")
    return 0


def cmd_stats(args):
    _, claims, claim_list, practice, _, _ = load_all(None)
    on = today()
    counts = {}
    for _, _, c in claim_list:
        key = (c.get("status"), c.get("evidence"))
        counts[key] = counts.get(key, 0) + 1
    print("status\tevidence\tcount")
    for (st, ev), n in sorted(counts.items(), key=lambda x: (str(x[0][0]), str(x[0][1]))):
        print(f"{st}\t{ev}\t{n}")
    print(f"total\t\t{len(claim_list)}")
    pub = sum(1 for _, _, c in claim_list if is_publishable(c, on))
    print(f"publishable today (any year)\t{pub}")
    legacy = sum(1 for _, _, c in claim_list if c.get("legacy"))
    print(f"with legacy ID\t{legacy}")
    pst = {}
    for _, _, p in practice.values():
        pst[p.get("status")] = pst.get(p.get("status"), 0) + 1
    print("practice\t" + ", ".join(f"{k} {v}" for k, v in sorted(pst.items())))
    return 0


# ----------------------------------------------------------------------------- helpers: text, marker, quote

def cmd_text(args):
    src = Path(args.input)
    raw = src.read_bytes()
    try:
        content = raw.decode("utf-8")
    except UnicodeDecodeError:
        content = raw.decode("latin-1")
    head = content[:4000].lower()
    if "<html" in head or "<!doctype html" in head or "<body" in head or "<div" in head:
        text = html_to_text(content)
    elif head.lstrip().startswith("<?xml") or re.search(r"<[a-z][\w:-]*[ >]", head):
        text = xml_to_text(content)
    else:
        text = tidy_lines(content)
    Path(args.output).write_text(text, encoding="utf-8")
    print(f"{marker_of(text)}  {args.output}  ({len(text)} chars)")
    return 0


def cmd_marker(args):
    text = Path(args.file).read_text(encoding="utf-8", errors="replace")
    print(marker_of(text))
    return 0


def cmd_quote(args):
    _, claims, _, _, _, _ = load_all(None)
    if args.id not in claims:
        print(f"unknown claim {args.id}", file=sys.stderr)
        return 2
    quote = claims[args.id][2].get("quote")
    if not quote:
        print(f"{args.id} has no quote", file=sys.stderr)
        return 2
    raw = Path(args.file).read_text(encoding="utf-8", errors="replace")
    q = normalise(quote).lower()
    variants = [normalise(raw).lower(), normalise(re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", raw)).lower()]
    found = any(q in v for v in variants)
    first = " ".join(normalise(quote).split()[:4]).lower()
    lines = [str(no) for no, ln in enumerate(raw.splitlines(), 1) if first and first in normalise(ln).lower()]
    print(("FOUND" if found else "NOT FOUND") + f"  {args.id}" + (f"  (first words on line {', '.join(lines[:5])})"
                                                                     if lines else ""))
    return 0 if found else 1


def cmd_recheck(args):
    verified = parse_date(args.date)
    if verified is None:
        print("invalid date", file=sys.stderr)
        return 2
    ref = args.ref
    if ref in ("owner", "notfound"):
        print(default_recheck(ref, verified).isoformat())
        return 0
    sources, claims, _, _, _, _ = load_all(None)
    kind = "source"
    if ref in claims:
        c = claims[ref][2]
        if c.get("status") == "NOT_FOUND":
            print(default_recheck("notfound", verified).isoformat())
            return 0
        if c.get("evidence") == "owner":
            print(default_recheck("owner", verified).isoformat())
            return 0
        ref = c.get("source")
    if ref not in sources:
        print(f"unknown reference {args.ref}", file=sys.stderr)
        return 2
    s = sources[ref][2]
    print(default_recheck(kind, verified, s.get("tier"), s.get("url")).isoformat())
    return 0


def cmd_assign_ids(args):
    sources, claims, claim_list, practice, practice_list, _ = load_all(None)
    used_c = [int(i[2:]) for i in claims if isinstance(i, str) and RE_CLAIM_ID.match(i)]
    used_p = [int(i[2:]) for i in practice if isinstance(i, str) and RE_PRACTICE_ID.match(i)]
    next_c, next_p = max(used_c, default=0) + 1, max(used_p, default=0) + 1
    mapping = {}
    for _, _, c in claim_list:
        cid = c.get("id")
        if isinstance(cid, str) and cid.startswith("C-NEW") and cid not in mapping:
            mapping[cid] = f"C-{next_c:04d}"
            next_c += 1
    for _, _, p in practice_list:
        pid = p.get("id")
        if isinstance(pid, str) and pid.startswith("P-NEW") and pid not in mapping:
            mapping[pid] = f"P-{next_p:03d}"
            next_p += 1
    if not mapping:
        print("no placeholder IDs")
        return 0
    pattern = re.compile("|".join(re.escape(k) for k in sorted(mapping, key=len, reverse=True)) + r"(?![\w-])")
    targets = claim_files() + [PRACTICE_FILE, TABLE_FILE] + sorted(VIEWS.rglob("*.md")) + sorted(SITE.glob("*.md"))
    targets += [ROOT / "QUEUE.md"]
    for path in targets:
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        new = pattern.sub(lambda m: mapping[m.group(0)], text)
        if new != text:
            path.write_text(new, encoding="utf-8")
    for k, v in mapping.items():
        print(f"{k} -> {v}")
    return 0


# ----------------------------------------------------------------------------- locked writes

LOCK_FILE = ROOT / ".work" / "kb.lock"
COUNTER_FILE = ROOT / ".work" / "kb-counters.json"


@contextlib.contextmanager
def locked():
    LOCK_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(LOCK_FILE, "w") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)


def atomic_write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp{os.getpid()}")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def read_json_lines(arg):
    if arg == "-":
        raw = sys.stdin.read()
    elif arg.startswith("@"):
        raw = Path(arg[1:]).read_text(encoding="utf-8")
    else:
        raw = arg
    raw = raw.strip()
    if not raw:
        return []
    try:
        obj = json.loads(raw)
        return obj if isinstance(obj, list) else [obj]
    except json.JSONDecodeError:
        out = []
        for no, line in enumerate(raw.splitlines(), 1):
            if line.strip():
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError as exc:
                    raise SystemExit(f"input line {no}: not JSON ({exc.msg})")
        return out


def ordered(rec, fields):
    return {f: rec.get(f) for f in fields}


def counters():
    try:
        return json.loads(COUNTER_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def save_counters(c):
    atomic_write(COUNTER_FILE, json.dumps(c))


def defaults_claim(rec):
    base = {f: None for f in CLAIM_FIELDS}
    base["conflicts"] = []
    base.update(rec)
    return base


def cmd_claims_add(args):
    slug = args.slug
    if not re.fullmatch(r"[a-z0-9-]+", slug):
        print("slug must be lowercase letters, digits and hyphens", file=sys.stderr)
        return 2
    recs = read_json_lines(args.json)
    for r in recs:
        unknown = set(r) - set(CLAIM_FIELDS)
        if unknown:
            print(f"unknown field(s): {', '.join(sorted(unknown))}", file=sys.stderr)
            return 2
    with locked():
        _, claims, _, _, _, _ = load_all(None)
        used = [int(i[2:]) for i in claims if isinstance(i, str) and RE_CLAIM_ID.match(i)]
        c = counters()
        nxt = max(max(used, default=0), c.get("claim", 0)) + 1
        path = CLAIMS_DIR / f"{slug}.jsonl"
        text = path.read_text(encoding="utf-8") if path.exists() else ""
        if text and not text.endswith("\n"):
            text += "\n"
        for r in recs:
            r = defaults_claim(r)
            r["id"] = f"C-{nxt:04d}"
            print(r["id"])
            text += json.dumps(ordered(r, CLAIM_FIELDS), ensure_ascii=False) + "\n"
            c["claim"] = nxt
            nxt += 1
        atomic_write(path, text)
        save_counters(c)
    return 0


def apply_claim_patches(patches, quiet=False):
    """Apply patches ({"id": ..., fields}) to the claim files under the lock. Returns an exit code."""
    with locked():
        files = {}
        where = {}
        for path in claim_files():
            lines = path.read_text(encoding="utf-8").splitlines()
            files[path] = lines
            for i, line in enumerate(lines):
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if isinstance(rec, dict) and isinstance(rec.get("id"), str):
                    where[rec["id"]] = (path, i)
        for pt in patches:
            if pt["id"] not in where:
                print(f"unknown claim {pt['id']}", file=sys.stderr)
                return 2
        changed = set()
        for pt in patches:
            path, i = where[pt["id"]]
            rec = json.loads(files[path][i])
            if "legacy" in pt and pt["legacy"] != rec.get("legacy"):
                print(f"{pt['id']}: legacy is never changed", file=sys.stderr)
                return 2
            rec.update({k: v for k, v in pt.items() if k != "id"})
            files[path][i] = json.dumps(ordered(defaults_claim(rec), CLAIM_FIELDS), ensure_ascii=False)
            changed.add(path)
            if not quiet:
                print(f"patched {pt['id']} in {rel(path)}")
        for path in changed:
            atomic_write(path, "\n".join(files[path]) + "\n")
    return 0


def cmd_claims_patch(args):
    patches = read_json_lines(args.json)
    for pt in patches:
        if not isinstance(pt, dict) or not isinstance(pt.get("id"), str):
            print("each patch needs an 'id'", file=sys.stderr)
            return 2
        bad = set(pt) - set(CLAIM_FIELDS)
        if bad:
            print(f"{pt['id']}: unknown field(s): {', '.join(sorted(bad))}", file=sys.stderr)
            return 2
        if "legacy" in pt:
            print(f"{pt['id']}: legacy is never changed", file=sys.stderr)
            return 2
    return apply_claim_patches(patches)


def set_source_fields(sid, fields):
    """Merge fields into one source under the lock. Returns True when the source exists."""
    with locked():
        lines = SOURCES_FILE.read_text(encoding="utf-8").splitlines()
        for i, line in enumerate(lines):
            rec = json.loads(line)
            if rec.get("id") == sid:
                rec.update(fields)
                lines[i] = json.dumps(ordered(rec, SOURCE_FIELDS), ensure_ascii=False)
                atomic_write(SOURCES_FILE, "\n".join(lines) + "\n")
                return True
    return False


def cmd_source_add(args):
    recs = read_json_lines(args.json)
    for r in recs:
        bad = set(r) - set(SOURCE_FIELDS)
        if bad:
            print(f"unknown field(s): {', '.join(sorted(bad))}", file=sys.stderr)
            return 2
    with locked():
        rows = read_jsonl(SOURCES_FILE)
        used = [int(r.get("id")[2:]) for _, r in rows if isinstance(r.get("id"), str) and RE_SOURCE_ID.match(r["id"])]
        c = counters()
        nxt = max(max(used, default=0), c.get("source", 0)) + 1
        text = SOURCES_FILE.read_text(encoding="utf-8") if SOURCES_FILE.exists() else ""
        if text and not text.endswith("\n"):
            text += "\n"
        for r in recs:
            base = {f: None for f in SOURCE_FIELDS}
            base.update(r)
            base["id"] = f"S-{nxt:03d}"
            print(base["id"])
            text += json.dumps(ordered(base, SOURCE_FIELDS), ensure_ascii=False) + "\n"
            c["source"] = nxt
            nxt += 1
        atomic_write(SOURCES_FILE, text)
        save_counters(c)
    return 0


def cmd_source_set(args):
    pts = read_json_lines(args.json)
    if len(pts) != 1 or not isinstance(pts[0], dict):
        print("give one JSON object", file=sys.stderr)
        return 2
    pt = pts[0]
    bad = set(pt) - set(SOURCE_FIELDS)
    if bad or "id" in pt:
        print(f"invalid field(s): {', '.join(sorted(bad | ({'id'} & set(pt))))}", file=sys.stderr)
        return 2
    if set_source_fields(args.id, pt):
        print(f"updated {args.id}")
        return 0
    print(f"unknown source {args.id}", file=sys.stderr)
    return 2


# ----------------------------------------------------------------------------- scheduled-run helpers

RE_BWBR = re.compile(r"BWBR\d{7}")
BWB_MANIFEST = "https://repository.officiele-overheidspublicaties.nl/bwb/{}/manifest.xml"
CORE_TOPICS = ("directe-toegang", "verwijzing", "basisverzekering", "aanvullende-verzekering", "eigen-risico",
               "niet-gecontracteerd", "therapeut-eisen", "tarieven", "online")


def bwb_id(source):
    for url in (source.get("url"), source.get("alt_url")):
        if is_law_url(url):
            m = RE_BWBR.search(url)
            if m:
                return m.group(0)
    return None


def cmd_sweep_plan(args):
    sources, *_ = load_all(None)
    for sid in sorted(k for k in sources if isinstance(k, str)):
        s = sources[sid][2]
        bw = bwb_id(s)
        if bw:
            print(f"{sid}\tbwb\t{BWB_MANIFEST.format(bw)}\t-")
        else:
            print(f"{sid}\tdoc\t{s.get('url') or '-'}\t{s.get('alt_url') or '-'}")
    return 0


def raw_to_text(raw_path, txt_path):
    """Turn a download into text the way researchers do: pdftotext -layout for a PDF, else `text`."""
    data = raw_path.read_bytes()
    if data[:5] == b"%PDF-":
        res = subprocess.run(["pdftotext", "-layout", str(raw_path), str(txt_path)], capture_output=True, text=True)
        if res.returncode != 0:
            raise RuntimeError(f"pdftotext failed: {res.stderr.strip()[:200]}")
        return txt_path.read_text(encoding="utf-8", errors="replace")
    try:
        content = data.decode("utf-8")
    except UnicodeDecodeError:
        content = data.decode("latin-1")
    head = content[:4000].lower()
    if "<html" in head or "<!doctype html" in head or "<body" in head or "<div" in head:
        text = html_to_text(content)
    elif head.lstrip().startswith("<?xml") or re.search(r"<[a-z][\w:-]*[ >]", head):
        text = xml_to_text(content)
    else:
        text = tidy_lines(content)
    txt_path.write_text(text, encoding="utf-8")
    return text


def quote_in(text, quote):
    q = normalise(quote).lower()
    variants = (normalise(text).lower(), normalise(re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", text)).lower())
    return any(q in v for v in variants)


def cmd_sweep_report(args):
    folder = Path(args.dir)
    record = parse_date(args.record) if args.record else None
    if args.record and record is None:
        print("invalid --record date", file=sys.stderr)
        return 2
    sources, claims, claim_list, *_ = load_all(None)
    cited = {}
    for _, _, c in claim_list:
        if c.get("source") and c.get("quote") and c.get("status") in ("CONFIRMED", "WEAK"):
            cited.setdefault(c["source"], []).append(c)
    counts = {}
    for sid in sorted(k for k in sources if isinstance(k, str)):
        s = sources[sid][2]
        raw = folder / f"{sid}.raw"
        code_file = folder / f"{sid}.code"
        if not raw.exists() and not code_file.exists():
            continue  # not fetched in this sweep
        code = code_file.read_text().split()[0] if code_file.exists() and code_file.read_text().strip() else "?"
        if code != "200" or not raw.exists() or raw.stat().st_size == 0:
            state, detail = "failed", f"HTTP {code}"
            if record:
                set_source_fields(sid, {"fetch": "failed", "fetched": record.isoformat()})
        elif bwb_id(s):
            m = re.search(r'_latestItem="([^"]+)"', raw.read_text(encoding="utf-8", errors="replace"))
            label = m.group(1) if m else None
            if label is None:
                state, detail = "failed", "no _latestItem in manifest"
            elif label == s.get("marker"):
                state, detail = "unchanged", label
                if record:
                    set_source_fields(sid, {"fetch": "ok", "fetched": record.isoformat()})
            elif s.get("marker") is None:
                state, detail = "first-marker", label
                if record:
                    set_source_fields(sid, {"fetch": "ok", "fetched": record.isoformat(), "marker": label})
            else:
                state, detail = "new-version", f"{label} (stored {s.get('marker')})"
        else:
            try:
                text = raw_to_text(raw, folder / f"{sid}.txt")
            except RuntimeError as exc:
                state, detail = "failed", str(exc)
            else:
                mk = marker_of(text)
                if mk == s.get("marker"):
                    state, detail = "unchanged", mk
                    if record:
                        set_source_fields(sid, {"fetch": "ok", "fetched": record.isoformat()})
                elif s.get("marker") is None:
                    state, detail = "first-marker", mk
                    if record:
                        set_source_fields(sid, {"fetch": "ok", "fetched": record.isoformat(), "marker": mk})
                else:
                    qs = cited.get(sid, [])
                    missing = [c["id"] for c in qs if not quote_in(text, c["quote"])]
                    state = "changed"
                    detail = (f"{mk} (stored {s.get('marker')}); quotes intact {len(qs) - len(missing)}/{len(qs)}"
                              + (f"; missing: {' '.join(missing)}" if missing else ""))
        counts[state] = counts.get(state, 0) + 1
        print(f"{sid}\t{state}\t{detail}")
    print("summary: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())))
    return 0


def cmd_reverify(args):
    on = parse_date(args.date) if args.date else today()
    if on is None:
        print("invalid --date", file=sys.stderr)
        return 2
    sources, claims, claim_list, *_ = load_all(None)
    if args.source not in sources:
        print(f"unknown source {args.source}", file=sys.stderr)
        return 2
    s = sources[args.source][2]
    if bwb_id(s):
        print(f"{args.source} is a law: a new version label means research, the same label means nothing to do")
        return 1
    text = Path(args.file).read_text(encoding="utf-8", errors="replace")
    mk = marker_of(text)
    if mk != s.get("marker"):
        print(f"{args.source} changed (marker {mk}, stored {s.get('marker')}): its claims go to research")
        return 1
    patches = []
    for _, _, c in claim_list:
        if c.get("source") != args.source or c.get("status") != "CONFIRMED" or c.get("evidence") != "full_text":
            continue
        if not c.get("quote") or not quote_in(text, c["quote"]):
            print(f"{c.get('id')}\tquote not found: research")
            continue
        rc = default_recheck("source", on, s.get("tier"), s.get("url"))
        patches.append({"id": c["id"], "verified": on.isoformat(), "recheck": rc.isoformat()})
        print(f"{c['id']}\tverified {on.isoformat()}\trecheck {rc.isoformat()}" + ("" if args.apply else "\t(dry run)"))
    if args.apply:
        set_source_fields(args.source, {"fetch": "ok", "fetched": on.isoformat()})
        if patches:
            return apply_claim_patches(patches, quiet=True)
    return 0


def cmd_rollover_plan(args):
    year, prev = args.year, args.year - 1
    sources, claims, claim_list, *_ = load_all(None)
    by_payer = {}
    for sid in sorted(k for k in sources if isinstance(k, str)):
        s = sources[sid][2]
        if s.get("tier") == 2 and s.get("period") == str(prev):
            by_payer.setdefault(s.get("publisher") or "?", []).append(s)
    print(f"# Tier-2 documents for {prev}, with candidate URLs for {year} (try them; a 200 and a PDF that names {year} is a lead)")
    for pub, rows in sorted(by_payer.items()):
        print(f"\n## {pub}")
        for s in rows:
            cands = []
            for u in (s.get("url"), s.get("alt_url")):
                if u and str(prev) in u:
                    cands.append(u.replace(str(prev), str(year)))
                if u and re.search(rf"(?<!\d){str(prev)[2:]}(\d\d)(?!\d)", u or ""):
                    cands.append(re.sub(rf"(?<!\d){str(prev)[2:]}(\d\d)(?!\d)", rf"{str(year)[2:]}\1", u))
            print(f"- {s['id']} {s.get('title')}")
            for u in dict.fromkeys(cands):
                print(f"  candidate: {u}")
    have = {}
    for _, _, c in claim_list:
        if c.get("status") == "CONFIRMED" and c.get("topic") in CORE_TOPICS and c.get("period") in (str(prev), str(year)):
            have.setdefault((c.get("payer"), c.get("topic")), set()).add(c.get("period"))
    print(f"\n# Core topics with CONFIRMED claims for {prev} but none for {year} (payer | topic)")
    n = 0
    for (payer, topic), periods in sorted(have.items(), key=lambda kv: (str(kv[0][0]), kv[0][1])):
        if str(prev) in periods and str(year) not in periods:
            n += 1
            print(f"- {payer} | {topic}")
    print(f"({n})")
    return 0


def cmd_claims_revert(args):
    try:
        before = records_at_rev(args.base)["claim"]
    except RuntimeError as exc:
        print(f"--base {args.base}: {exc}", file=sys.stderr)
        return 2
    patches = []
    for cid in args.ids:
        if cid not in before:
            print(f"{cid} did not exist at {args.base}: set it to REJECTED or WEAK with claims-patch instead",
                  file=sys.stderr)
            return 2
        patches.append(dict(before[cid]))
    rc = apply_claim_patches(patches, quiet=True)
    if rc == 0:
        for cid in args.ids:
            print(f"reverted {cid} to its state at {args.base}")
    return rc


def cmd_spread_rechecks(args):
    verified = parse_date(args.date)
    if verified is None:
        print("invalid date", file=sys.stderr)
        return 2
    sources, claims, claim_list, *_ = load_all(None)
    patches = []
    for _, _, c in claim_list:
        if c.get("status") != "CONFIRMED" or c.get("verified") != verified.isoformat():
            continue
        if c.get("evidence") == "owner":
            continue
        s = sources.get(c.get("source"), (None, None, {}))[2]
        default = default_recheck("source", verified, s.get("tier"), s.get("url"))
        if c.get("recheck") != default.isoformat():
            continue  # already set by hand: leave it
        days = (default - verified).days
        half = days // 2
        offset = int(hashlib.sha256(c["id"].encode()).hexdigest(), 16) % (days - half + 1)
        new = verified + dt.timedelta(days=half + offset)
        if new != default:
            patches.append({"id": c["id"], "recheck": new.isoformat()})
            print(f"{c['id']}\trecheck {default.isoformat()} -> {new.isoformat()}")
    print(f"({len(patches)} claims)" + ("" if args.apply else " dry run"))
    if args.apply and patches:
        return apply_claim_patches(patches, quiet=True)
    return 0


def cmd_list(args):
    _, claims, *_ = load_all(None)
    on = today()
    n = 0
    for cid in sorted(claims):
        c = claims[cid][2]
        if args.topic and c.get("topic") != args.topic:
            continue
        if args.payer and args.payer.lower() not in str(c.get("payer")).lower():
            continue
        if args.status and c.get("status") != args.status:
            continue
        pub = is_publishable(c, on, args.year)
        if args.publishable and not pub:
            continue
        print(f"{cid} {'P' if pub else '-'} [{c.get('status')}/{c.get('evidence')}] {c.get('payer')} | "
              f"{c.get('product')} | {c.get('part')} | {c.get('period')} | recheck {c.get('recheck')} | "
              f"{c.get('statement')}")
        n += 1
    print(f"{n} claims", file=sys.stderr)
    return 0


def cmd_sources_for(args):
    sources, claims, *_ = load_all(None)
    seen = []
    for cid in args.ids:
        if cid not in claims:
            print(f"unknown claim {cid}", file=sys.stderr)
            continue
        sid = claims[cid][2].get("source")
        if sid and sid not in seen:
            seen.append(sid)
    for sid in seen:
        s = sources.get(sid, (None, None, {}))[2]
        print(f"{sid}\t{s.get('url') or '-'}\t{s.get('alt_url') or '-'}")
    return 0


def texts_for(folder, sid):
    """Text versions of a downloaded source: (name, text) pairs."""
    out = []
    txt, raw = folder / f"{sid}.txt", folder / f"{sid}.raw"
    if not txt.exists() and raw.exists() and raw.stat().st_size:
        try:
            raw_to_text(raw, txt)
        except RuntimeError:
            pass
    if txt.exists():
        out.append((txt.name, txt.read_text(encoding="utf-8", errors="replace")))
    if raw.exists() and raw.read_bytes()[:5] == b"%PDF-":
        plain = folder / f"{sid}.plain.txt"
        if not plain.exists():
            subprocess.run(["pdftotext", str(raw), str(plain)], capture_output=True)
        if plain.exists():
            out.append((plain.name, plain.read_text(encoding="utf-8", errors="replace")))
    return out


def locate_quote(lines, quote):
    """(first, last) 0-based indexes of the lines that hold the quote, or None."""
    q = normalise(quote).lower()
    if not q:
        return None
    text = "\n".join(lines)
    keep = lambda m: m.group(1) + m.group(2) + "\n" * m.group(0).count("\n")
    for variant in (text, re.sub(r"(\w)-\s*\n\s*(\w+)", keep, text)):
        joined, starts, pos = [], [], 0
        for no, line in enumerate(variant.split("\n")):
            n = normalise(line).lower()
            if not n:
                continue
            starts.append((pos, no))
            joined.append(n)
            pos += len(n) + 1
        at = " ".join(joined).find(q)
        if at < 0:
            continue
        first = max(no for p, no in starts if p <= at)
        last = max(no for p, no in starts if p < at + len(q))
        return first, last
    return None


def cmd_passage(args):
    folder = Path(args.dir)
    sources, claims, *_ = load_all(None)
    for cid in args.ids:
        if cid not in claims:
            print(f"=== {cid}: unknown claim\n")
            continue
        c = claims[cid][2]
        print(f"=== {cid} [{c.get('status')}/{c.get('evidence')}] period {c.get('period')} | part {c.get('part')} | "
              f"payer {c.get('payer')} | product {c.get('product')} | topic {c.get('topic')}")
        print(f"statement: {c.get('statement')}")
        print(f"locator:   {c.get('locator')}")
        print(f"quote:     {c.get('quote')}")
        if c.get("superseded_by"):
            print(f"superseded_by: {c.get('superseded_by')}")
        if c.get("conflicts"):
            print(f"conflicts: {', '.join(c.get('conflicts'))}")
        for entry in c.get("searched") or []:
            if isinstance(entry, dict):
                print(f"searched:  {entry.get('date')} | {entry.get('where')} | {entry.get('query')}")
        sid = c.get("source")
        if not sid:
            print("source:    none\n")
            continue
        s = sources.get(sid, (None, None, {}))[2]
        print(f"source:    {sid} tier {s.get('tier')} period {s.get('period')} | {s.get('title')} | {s.get('url')}")
        texts = texts_for(folder, sid)
        if not texts:
            print(f"text:      not downloaded (expected {folder / (sid + '.raw')})\n")
            continue
        if not c.get("quote"):
            print("text:      claim has no quote\n")
            continue
        for name, text in texts:
            lines = text.splitlines()
            span = locate_quote(lines, c["quote"])
            if span is not None:
                first, last = span
                print(f"text:      quote FOUND in {name}, lines {first + 1}-{last + 1} (marked >)")
                lo, hi = max(0, first - args.lines), min(len(lines), last + args.lines + 1)
                for no in range(lo, hi):
                    mark = ">" if first <= no <= last else " "
                    print(f" {mark}{no + 1:6d}  {lines[no]}")
                break
        else:
            print(f"text:      quote NOT FOUND in {', '.join(n for n, _ in texts)}")
        print()
    return 0


def cmd_show(args):
    sources, claims, _, practice, _, _ = load_all(None)
    for table in (claims, sources, practice):
        if args.id in table:
            path, no, rec = table[args.id]
            print(f"# {rel(path)}:{no}")
            print(json.dumps(rec, ensure_ascii=False, indent=1))
            return 0
    print(f"unknown ID {args.id}", file=sys.stderr)
    return 2


def main(argv=None):
    if hasattr(signal, "SIGPIPE"):
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)  # quiet when piped into head
    ap = argparse.ArgumentParser(prog="kb.py", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("validate")
    p.add_argument("--base", help="git revision whose IDs must all still exist")
    p.set_defaults(func=cmd_validate)
    sub.add_parser("build").set_defaults(func=cmd_build)
    p = sub.add_parser("stale")
    p.add_argument("--on", help="evaluate on this date instead of today (planning only)")
    p.set_defaults(func=cmd_stale)
    p = sub.add_parser("find")
    p.add_argument("words", nargs="+")
    p.set_defaults(func=cmd_find)
    sub.add_parser("stats").set_defaults(func=cmd_stats)
    p = sub.add_parser("changes")
    p.add_argument("--base", required=True, help="git revision to compare with")
    p.add_argument("--ids", action="store_true", help="print only the IDs of new or changed claims")
    p.add_argument("--check", action="store_true", help="exit 1 when over the bound of one scheduled run")
    p.set_defaults(func=cmd_changes)
    p = sub.add_parser("text")
    p.add_argument("input")
    p.add_argument("output")
    p.set_defaults(func=cmd_text)
    p = sub.add_parser("marker")
    p.add_argument("file")
    p.set_defaults(func=cmd_marker)
    p = sub.add_parser("quote")
    p.add_argument("id")
    p.add_argument("file")
    p.set_defaults(func=cmd_quote)
    p = sub.add_parser("recheck")
    p.add_argument("ref")
    p.add_argument("date")
    p.set_defaults(func=cmd_recheck)
    sub.add_parser("assign-ids").set_defaults(func=cmd_assign_ids)
    sub.add_parser("sweep-plan").set_defaults(func=cmd_sweep_plan)
    p = sub.add_parser("sweep-report")
    p.add_argument("dir")
    p.add_argument("--record", metavar="DATE", help="store fetch date (unchanged) or failure (failed) in sources")
    p.set_defaults(func=cmd_sweep_report)
    p = sub.add_parser("reverify")
    p.add_argument("source")
    p.add_argument("file")
    p.add_argument("--date", help="verification date (default today)")
    p.add_argument("--apply", action="store_true", help="write the new dates")
    p.set_defaults(func=cmd_reverify)
    p = sub.add_parser("rollover-plan")
    p.add_argument("year", type=int)
    p.set_defaults(func=cmd_rollover_plan)
    p = sub.add_parser("claims-revert")
    p.add_argument("--base", required=True)
    p.add_argument("ids", nargs="+")
    p.set_defaults(func=cmd_claims_revert)
    p = sub.add_parser("spread-rechecks")
    p.add_argument("date")
    p.add_argument("--apply", action="store_true")
    p.set_defaults(func=cmd_spread_rechecks)
    p = sub.add_parser("list")
    p.add_argument("--topic")
    p.add_argument("--payer")
    p.add_argument("--status", choices=STATUSES)
    p.add_argument("--year", type=int)
    p.add_argument("--publishable", action="store_true")
    p.set_defaults(func=cmd_list)
    p = sub.add_parser("sources-for")
    p.add_argument("ids", nargs="+")
    p.set_defaults(func=cmd_sources_for)
    p = sub.add_parser("passage")
    p.add_argument("--dir", required=True)
    p.add_argument("--lines", type=int, default=8)
    p.add_argument("ids", nargs="+")
    p.set_defaults(func=cmd_passage)
    p = sub.add_parser("show")
    p.add_argument("id")
    p.set_defaults(func=cmd_show)
    p = sub.add_parser("claims-add")
    p.add_argument("slug")
    p.add_argument("json")
    p.set_defaults(func=cmd_claims_add)
    p = sub.add_parser("claims-patch")
    p.add_argument("json")
    p.set_defaults(func=cmd_claims_patch)
    p = sub.add_parser("source-add")
    p.add_argument("json")
    p.set_defaults(func=cmd_source_add)
    p = sub.add_parser("source-set")
    p.add_argument("id")
    p.add_argument("json")
    p.set_defaults(func=cmd_source_set)
    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
