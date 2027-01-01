"""Adds one or more journal entries to the right year file, newest first.

TEXT  the entry. May also be a Markdown export with "### 12 July 2026" date lines.
DATE  optional: 2026-07-12 or 12 July 2026. Empty means today in Hamburg.
"""
import os, re, sys
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

MONTHS = "January February March April May June July August September October November December".split()
HEAD = re.compile(r"^#{1,6} +(\d{1,2}) +([A-Za-z]+),? +(\d{4}) *$", re.M)


def to_date(day, month, year):
    names = [m.lower() for m in MONTHS]
    hit = [i for i, m in enumerate(names) if m == month.lower() or (len(month) == 3 and m.startswith(month.lower()))]
    try:
        return date(int(year), hit[0] + 1, int(day))
    except (IndexError, ValueError):
        return None


def read_date(text):
    text = text.strip()
    if not text:
        return datetime.now(ZoneInfo("Europe/Berlin")).date()
    m = re.match(r"(\d{4})-(\d{1,2})-(\d{1,2})", text)
    try:
        d = date(*map(int, m.groups())) if m else None
    except ValueError:
        d = None
    m = re.fullmatch(r"(\d{1,2})\.? +([A-Za-z]+),? +(\d{4})", text)
    d = d or (to_date(*m.groups()) if m else None)
    if not d:
        sys.exit(f"Could not read the date: {text!r}. Use 2026-07-12 or 12 July 2026.")
    return d


def title(d):
    return f"### {d.day:02d} {MONTHS[d.month - 1]} {d.year}"


def add(folder, d, body):
    path = Path(folder) / f"{d.year}.md"
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    heads = list(HEAD.finditer(text))
    for n, h in enumerate(heads):
        if to_date(*h.groups()) != d:
            continue
        end = heads[n + 1].start() if n + 1 < len(heads) else len(text)
        if body in text[h.end():end]:
            return f"{title(d)[4:]} already has this text"
        old = text[:end].rstrip()
        path.write_text((old + "\n\n" + body + "\n\n" + text[end:]).rstrip() + "\n", encoding="utf-8")
        return f"added to {title(d)[4:]}"
    at = next((h.start() for h in heads if (x := to_date(*h.groups())) and x < d), len(text))
    before = text[:at].rstrip()
    new = (before + "\n\n" if before else "") + title(d) + "\n\n" + body + "\n\n" + text[at:]
    path.write_text(new.rstrip() + "\n", encoding="utf-8")
    return f"new entry {title(d)[4:]}"


def main(folder="."):
    text = os.environ.get("TEXT", "").replace("\r\n", "\n").strip()
    if not text:
        sys.exit("The entry is empty.")
    heads = list(HEAD.finditer(text))
    if heads:
        if text[:heads[0].start()].strip():
            sys.exit("There is text before the first date line.")
        for n, h in enumerate(heads):
            d = to_date(*h.groups())
            if not d:
                sys.exit(f"This date does not exist: {h.group(0)}")
            body = text[h.end():heads[n + 1].start() if n + 1 < len(heads) else len(text)].strip()
            if body:
                print(add(folder, d, body))
    else:
        print(add(folder, read_date(os.environ.get("DATE", "")), text))


if __name__ == "__main__":
    main(*sys.argv[1:])
