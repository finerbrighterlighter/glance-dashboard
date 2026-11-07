#!/usr/bin/env python3
"""Research impact from OpenAlex -> assets/openalex/impact.json for the Home page.

Source: OpenAlex API, anonymous (no key needed at this volume). Author = ORCID below, the same
one the Hugo site's #metrics sentence uses. Calls per run: author, own works, citing works.
  headline   cited_by_count, h-index, i10-index, works_count (author record)
  by year    citations binned by the CITING work's publication year. The author record's
             counts_by_year is binned by the cited paper's year, so it is not used.
  recent     citing works newest first by first-seen date (then publication date), each with
             the paper(s) of yours it cites
  new        citing works first seen in the last 30 days (state kept in assets/openalex/seen.json;
             the first run seeds each work with its publication date, so it does not read "+35")
Run every 6 h from cron. On failure the previous file is kept.
"""
import json
import sys
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "assets" / "openalex"
ORCID = "0000-0002-1076-9513"
API = "https://api.openalex.org"


def get(path, **params):
    url = f"{API}/{path}?{urllib.parse.urlencode(params)}" if params else f"{API}/{path}"
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "glance-openalex-cache"}), timeout=30) as r:
        return json.load(r)


def flag(code):
    """ISO alpha-2 -> regional-indicator flag emoji."""
    return "".join(chr(0x1F1E6 + ord(ch) - 65) for ch in code.upper()) if len(code) == 2 and code.isalpha() else code


# Titles some journals store in ALL CAPS get title case. Small words stay lower (English, Indonesian,
# Romance); words with digits and known acronyms keep their case.
SMALL = set("a an and as at but by for from in into nor of on or per the to via vs with "
            "dan di ke dari pada untuk dengan yang dalam atau terhadap "
            "de del la las los el y e da do das dos des du le les et en".split())
ACRONYMS = {"AI", "ML", "MCAR", "MAR", "MNAR", "HIV", "AIDS", "COVID", "BMI", "ICU", "CKD", "SGLT2", "RCT", "USA", "UK",
            "WHO", "DNA", "RNA", "MRI", "CT", "II", "III", "IV"}


def recase(title):
    letters = [ch for ch in title if ch.isalpha()]
    if len(letters) < 12 or sum(ch.isupper() for ch in letters) / len(letters) < 0.8:
        return title
    out = []
    for i, word in enumerate(title.split()):
        def part(p, first):
            core = p.strip("()[]:;,.?!\"'")
            if core.upper() in ACRONYMS or any(ch.isdigit() for ch in core):
                return p
            low = p.lower()
            if not first and core.lower() in SMALL:
                return low
            return low[:1].upper() + low[1:] if low[:1].isalpha() else low[:1] + low[1:2].upper() + low[2:]
        after_colon = i > 0 and out[-1].endswith(":")
        out.append("-".join(part(p, (i == 0 or after_colon) and j == 0) for j, p in enumerate(word.split("-"))))
    return " ".join(out)


def short_id(url):
    return url.rsplit("/", 1)[-1]


def all_pages(path, **params):
    """Cursor paging; OpenAlex caps per-page at 200."""
    cursor, out = "*", []
    while cursor:
        page = get(path, cursor=cursor, **{"per-page": 200}, **params)
        out += page["results"]
        cursor = page["meta"].get("next_cursor")
    return out



def build(today):
    author = get(f"authors/orcid:{ORCID}")
    aid = short_id(author["id"])
    mine = all_pages("works", filter=f"author.id:{aid}", select="id,title,publication_year")
    titles = {short_id(w["id"]): w["title"] or "" for w in mine}

    citing = []
    ids = list(titles)
    for i in range(0, len(ids), 50):  # OR filter takes up to 100 values; stay well under
        citing += all_pages(
            "works",
            filter="cites:" + "|".join(ids[i : i + 50]),
            select="id,doi,title,publication_date,publication_year,primary_location,authorships,referenced_works",
        )
    citing = list({c["id"]: c for c in citing}.values())

    # Citations per year by when the citing work appeared; one citing work can cite several papers.
    by_year = {}
    for c in citing:
        hits = sum(1 for r in c["referenced_works"] if short_id(r) in titles)
        by_year[c["publication_year"]] = by_year.get(c["publication_year"], 0) + hits
    first_year = min([w["publication_year"] for w in mine] + [today.year])
    years = list(range(max(first_year, today.year - 7), today.year + 1))
    peak = max([by_year.get(y, 0) for y in years] + [1])

    seen_path = OUT_DIR / "seen.json"
    seen = json.loads(seen_path.read_text()) if seen_path.exists() else None
    if seen is None:  # first run: back-date to publication so history doesn't read as all new
        seen = {short_id(c["id"]): c["publication_date"] for c in citing}
    for c in citing:
        seen.setdefault(short_id(c["id"]), today.isoformat())
    cutoff = (today - timedelta(days=30)).isoformat()
    new_30d = sum(1 for c in citing if seen[short_id(c["id"])] >= cutoff)

    recent = []
    # Newest to me first: first-seen date, then publication date. Late-linked citations go on top.
    for c in sorted(citing, key=lambda c: (seen[short_id(c["id"])], c["publication_date"] or ""), reverse=True)[:4]:
        source = ((c.get("primary_location") or {}).get("source") or {}).get("display_name") or ""
        # Countries of the citing paper's authors (from their institutions), shown as flags;
        # the institutions go in the hover text.
        countries, institutions = [], []
        for a in c.get("authorships") or []:
            for code in a.get("countries") or []:
                if code not in countries:
                    countries.append(code)
            for inst in a.get("institutions") or []:
                if inst.get("display_name") and inst["display_name"] not in institutions:
                    institutions.append(inst["display_name"])
        cites = [recase(" ".join(titles[short_id(r)].split())) for r in c["referenced_works"] if short_id(r) in titles]
        recent.append({
            "date": datetime.fromisoformat(c["publication_date"]).strftime("%d %b %Y"),
            "title": recase(" ".join((c["title"] or "(untitled)").split())),  # full; CSS truncates to the width
            "url": c.get("doi") or c["id"],  # DOI when OpenAlex has one, else the OpenAlex page
            "source": source,
            "flags": " ".join(flag(c) for c in countries[:3]),
            "institutions": "; ".join(institutions),
            "cites": "; ".join(cites),
        })

    stats = author.get("summary_stats") or {}
    return {
        "updated": datetime.now().strftime("%d %b %H:%M"),
        "profile": author["id"],
        "citations": author["cited_by_count"],
        "new_30d": new_30d,
        "h_index": stats.get("h_index", 0),
        "i10_index": stats.get("i10_index", 0),
        "works": author["works_count"],
        "years": [{"year": y, "count": by_year.get(y, 0), "pct": round(100 * by_year.get(y, 0) / peak)} for y in years],
        "recent": recent,
    }, seen


def main():
    try:
        data, seen = build(date.today())
    except Exception as e:  # keep the previous file
        print(f"{datetime.now().isoformat(timespec='seconds')} openalex_cache failed: {e}", file=sys.stderr)
        sys.exit(1)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, payload in (("seen.json", seen), ("impact.json", data)):
        tmp = OUT_DIR / f"{name}.tmp"
        tmp.write_text(json.dumps(payload, indent=1, ensure_ascii=False))
        tmp.replace(OUT_DIR / name)


if __name__ == "__main__":
    main()
