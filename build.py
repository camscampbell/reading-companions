#!/usr/bin/env python3
"""
Build static pages for Cams Campbell Reads from the Anna Karenina Google Sheet.

Two source modes:

  # production: fetch the live Sheet (needs the Sheet to be link-viewable)
  python3 build.py --sheet 1_Vdzi6Bb-XCLSXEPSIg_FyWNku1TBt0dvSu126cqiUE

  # offline: build from a downloaded multi-tab export
  python3 build.py --local data/anna-karenina-export.csv

Stdlib only, so the GitHub Action needs no pip install.
"""

from __future__ import annotations

import argparse
import csv
import html
import io
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE / "site"

TABS = ["Translation Comp", "Schedule", "Characters"]

# Columns in the Translation Comp tab that are not translations.
META_COLS = {
    "text location",
    "page no in bartlett hardback for reference",
    "russian",
    "commentary",
    "publish",
    "notes",
}

ROMAN = re.compile(r"^(?=[IVXLC]+$)M*(C[MD]|D?C{0,3})(X[CL]|L?X{0,3})(I[XV]|V?I{0,3})$")
PART_CHAP = re.compile(r"^\s*(\d+)\s*,\s*([IVXLC]+)\s*$", re.I)
ORDINALS = {
    1: "One", 2: "Two", 3: "Three", 4: "Four",
    5: "Five", 6: "Six", 7: "Seven", 8: "Eight",
}


# --------------------------------------------------------------------------- #
# loading
# --------------------------------------------------------------------------- #

def fetch_tab(sheet_id: str, tab: str) -> list[list[str]]:
    """One gviz CSV request per tab."""
    url = (
        f"https://docs.google.com/spreadsheets/d/{sheet_id}/gviz/tq"
        f"?tqx=out:csv&sheet={urllib.parse.quote(tab)}"
    )
    with urllib.request.urlopen(url, timeout=30) as resp:
        text = resp.read().decode("utf-8")
    return list(csv.reader(io.StringIO(text)))


def split_local(path: Path) -> dict[str, list[list[str]]]:
    """A multi-tab export uses '## Sheet name: X' marker lines between tabs."""
    sheets: dict[str, list[list[str]]] = {}
    current = None
    with path.open(encoding="utf-8") as fh:
        for row in csv.reader(fh):
            if row and row[0].startswith("## Sheet name:"):
                current = row[0].split(":", 1)[1].strip()
                sheets[current] = []
                continue
            if current is None:
                current = "Sheet1"
                sheets[current] = []
            sheets[current].append(row)
    return sheets


def load(args) -> dict[str, list[list[str]]]:
    if args.local:
        return split_local(Path(args.local))
    return {tab: fetch_tab(args.sheet, tab) for tab in TABS}


def rows_of(sheets, tab):
    """Non-empty rows of a tab, header first."""
    return [r for r in sheets.get(tab, []) if any(c.strip() for c in r)]


def as_dicts(rows: list[list[str]], header_row: int = 0) -> tuple[list[str], list[dict]]:
    if not rows:
        return [], []
    header = [h.strip() for h in rows[header_row]]
    out = []
    for raw in rows[header_row + 1:]:
        padded = list(raw) + [""] * (len(header) - len(raw))
        out.append({header[i]: padded[i].strip() for i in range(len(header))})
    return header, out


# --------------------------------------------------------------------------- #
# formatting
# --------------------------------------------------------------------------- #

def pretty_location(raw: str) -> str:
    """'1, I' -> 'Part One, Chapter I'. Anything unrecognised passes through."""
    m = PART_CHAP.match(raw or "")
    if not m:
        return raw
    part, chap = int(m.group(1)), m.group(2).upper()
    if part not in ORDINALS or not ROMAN.match(chap):
        return raw
    return f"Part {ORDINALS[part]}, Chapter {chap}"


ROMAN_VALUES = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}


def roman_to_int(s: str) -> int:
    total = 0
    for i, ch in enumerate(s):
        v = ROMAN_VALUES.get(ch, 0)
        nxt = ROMAN_VALUES.get(s[i + 1], 0) if i + 1 < len(s) else 0
        total += -v if v < nxt else v
    return total


def novel_order(raw: str):
    """Sort key putting passages in the order a reader meets them in the book.

    'First page' sits just before Part One, Chapter I; anything the parser cannot
    place keeps its Sheet order at the end rather than being guessed at.
    """
    raw = (raw or "").strip()
    if raw.lower() in {"first page", "first line", "opening"}:
        return (1, 1, -1)
    m = PART_CHAP.match(raw)
    if m and ROMAN.match(m.group(2).upper()):
        return (int(m.group(1)), roman_to_int(m.group(2).upper()), 0)
    return (999, 0, 0)


def slugify(text: str, fallback: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")
    return s or fallback


def translator_label(col: str) -> tuple[str, str]:
    """'Pevear & Volokhonsky (2000)' -> ('Pevear & Volokhonsky', '2000')."""
    m = re.match(r"^(.*?)\s*\((\d{4})\)\s*$", col)
    return (m.group(1).strip(), m.group(2)) if m else (col, "")


def e(text: str) -> str:
    return html.escape(text or "")


# --------------------------------------------------------------------------- #
# page shell
# --------------------------------------------------------------------------- #

def page(title: str, description: str, body: str, subscribe: bool = True) -> str:
    cta = """
    <aside class="cta">
      <p><strong>A slow read of <em>Anna Karenina</em> is running now</strong> &mdash;
      fourteen monthly instalments, following Tolstoy&rsquo;s own serialisation schedule.</p>
      <p><a href="https://camscampbellreads.substack.com/">Read along at Cams Campbell Reads &rarr;</a></p>
    </aside>""" if subscribe else ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(description)}">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@fontsource/lora@5.0.19/index.min.css">
<link rel="stylesheet" href="style.css">
</head>
<body>
<header class="masthead">
  <p class="wordmark"><a href="index.html">Cams Campbell Reads</a></p>
</header>
<main>
{body}
{cta}
</main>
<footer>
  <p>Compiled by <a href="https://camscampbellreads.substack.com/">Cams Campbell</a>.
  Quotations from each translation appear for comparison and criticism; rights remain with
  their translators and publishers.</p>
</footer>
</body>
</html>
"""


# --------------------------------------------------------------------------- #
# translations page
# --------------------------------------------------------------------------- #

def build_translations(sheets) -> tuple[str, list[str]]:
    warnings: list[str] = []
    rows = rows_of(sheets, "Translation Comp")
    header, records = as_dicts(rows)
    if not records:
        return "", ["Translation Comp tab is empty."]

    translators = [c for c in header if c and c.strip().lower() not in META_COLS]
    has_commentary = any(c.strip().lower() == "commentary" for c in header)
    has_publish = any(c.strip().lower() == "publish" for c in header)

    if not has_commentary:
        warnings.append(
            "No 'Commentary' column in the Sheet - passages render without commentary."
        )
    if not has_publish:
        warnings.append(
            "No 'Publish' column in the Sheet - every passage is included on the public page."
        )

    def included(rec):
        if not has_publish:
            return True
        return rec.get("Publish", "").strip().lower() in {"y", "yes", "true", "1", "x"}

    kept = [r for r in records if included(r)]
    # Python's sort is stable, so rows sharing a chapter keep their Sheet order.
    kept.sort(key=lambda r: novel_order(r.get("Text Location", "")))

    roster = "\n".join(
        f"      <li><span class=\"who\">{e(n)}</span>"
        f"<span class=\"year\">{e(y)}</span></li>"
        for n, y in (translator_label(t) for t in translators)
    )

    # Work out one label and one unique anchor per passage first, so the contents
    # list and the sections below it cannot drift apart. Repeated locations
    # ("First page" three times over) get numbered rather than colliding.
    labels = [pretty_location(r.get("Text Location", "")) for r in kept]
    totals: dict[str, int] = {}
    for lab in labels:
        totals[lab] = totals.get(lab, 0) + 1

    entries = []
    seen: dict[str, int] = {}
    for i, (rec, lab) in enumerate(zip(kept, labels), 1):
        raw_loc = rec.get("Text Location", "")
        if raw_loc and lab == raw_loc and PART_CHAP.match(raw_loc):
            warnings.append(
                f"Passage {i}: location {raw_loc!r} is not a valid part/chapter reference."
            )
        n = seen[lab] = seen.get(lab, 0) + 1
        label = f"{lab} ({n})" if totals[lab] > 1 and lab else lab
        anchor = slugify(label, f"passage-{i}")
        entries.append((anchor, label, rec, i))

    blocks = []
    for anchor, loc, rec, i in entries:
        page_no = rec.get("Page no in Bartlett hardback for reference", "")
        russian = rec.get("Russian", "")

        renderings = []
        for col in translators:
            text = rec.get(col, "")
            if not text:
                continue
            who, year = translator_label(col)
            renderings.append(
                f"""        <div class="rendering">
          <p class="translator">{e(who)}{f' <span class="year">{e(year)}</span>' if year else ''}</p>
          <p class="text">{e(text)}</p>
        </div>"""
            )
        if not renderings:
            continue

        commentary = rec.get("Commentary", "") if has_commentary else ""
        commentary_html = (
            f'\n        <div class="commentary"><p>{e(commentary)}</p></div>'
            if commentary else ""
        )
        ref = e(loc) or f"Passage {i}"
        page_ref = f' <span class="page">p.&thinsp;{e(page_no)}</span>' if page_no else ""

        blocks.append(f"""    <section class="passage" id="{anchor}">
      <h2><a href="#{anchor}">{ref}</a>{page_ref}</h2>
      <p class="russian" lang="ru">{e(russian)}</p>
      <div class="renderings count-{len(renderings)}">
{chr(10).join(renderings)}
      </div>{commentary_html}
    </section>""")

    toc = "\n".join(
        f'      <li><a href="#{anchor}">{e(label or f"Passage {i}")}</a></li>'
        for anchor, label, _rec, i in entries
    )

    body = f"""  <article>
    <h1>Which translation of <em>Anna Karenina</em> should you read?</h1>

    <div class="lede editorial-placeholder">
      <p><em>[Your introduction goes here &mdash; a few hundred words on how to choose a
      translation, what you look for, and what the comparisons below show. This is the part
      that makes the page worth reading and worth finding; replace this block before
      publishing.]</em></p>
    </div>

    <h2 class="plain">The translations compared</h2>
    <ul class="roster">
{roster}
    </ul>

    <h2 class="plain">Passages</h2>
    <ul class="toc">
{toc}
    </ul>

{chr(10).join(blocks)}
  </article>"""

    description = (
        "Nine English translations of Anna Karenina set side by side against Tolstoy's "
        "Russian, passage by passage."
    )
    return page("Which translation of Anna Karenina should you read?", description, body), warnings


# --------------------------------------------------------------------------- #
# characters page
# --------------------------------------------------------------------------- #

def build_characters(sheets) -> tuple[str, list[str]]:
    rows = rows_of(sheets, "Characters")
    if not rows:
        return "", ["Characters tab is empty."]

    # The tab opens with a title line and a note before the real header row.
    header_idx = next(
        (i for i, r in enumerate(rows) if r and r[0].strip().lower() == "group"), None
    )
    if header_idx is None:
        return "", ["Could not find the 'Group' header row in the Characters tab."]

    note = rows[1][0].strip() if len(rows) > 1 and header_idx > 1 else ""
    _, records = as_dicts(rows, header_row=header_idx)

    groups: dict[str, dict[str, list[dict]]] = {}
    for rec in records:
        if not rec.get("Name"):
            continue
        groups.setdefault(rec.get("Group", "Other"), {}).setdefault(
            rec.get("Subgroup", ""), []
        ).append(rec)

    sections = []
    for group, subgroups in groups.items():
        parts = [f'    <section class="chargroup">\n      <h2>{e(group)}</h2>']
        for subgroup, people in subgroups.items():
            if subgroup:
                parts.append(f'      <h3>{e(subgroup)}</h3>')
            parts.append('      <dl class="chars">')
            for p in people:
                full = p.get("Full name", "")
                full_html = f' <span class="fullname">{e(full)}</span>' if full else ""
                parts.append(
                    f'        <dt>{e(p["Name"])}{full_html}</dt>\n'
                    f'        <dd>{e(p.get("Description",""))}</dd>'
                )
            parts.append('      </dl>')
        parts.append('    </section>')
        sections.append("\n".join(parts))

    note_html = f'\n    <p class="lede">{e(note)}</p>' if note else ""
    body = f"""  <article>
    <h1>The characters of <em>Anna Karenina</em></h1>{note_html}

{chr(10).join(sections)}
  </article>"""

    count = sum(len(p) for sg in groups.values() for p in sg.values())
    return page(
        "The characters of Anna Karenina",
        f"All {count} named characters in Anna Karenina, grouped by family, "
        "with patronymics and relationships - and no plot spoilers.",
        body,
    ), []


# --------------------------------------------------------------------------- #
# index
# --------------------------------------------------------------------------- #

def build_index(sheets) -> str:
    sched = rows_of(sheets, "Schedule")
    _, records = as_dicts(sched)
    upcoming = [
        r for r in records
        if r.get("Chapters to Read") and r.get("Read by")
    ]
    sched_rows = "\n".join(
        f"      <tr><td>{e(r.get('Chapters to Read',''))}</td>"
        f"<td class=\"when\">{e(r.get('Read by',''))}</td></tr>"
        for r in upcoming
    )
    sched_html = f"""
    <h2>The <em>Anna Karenina</em> reading schedule</h2>
    <table class="schedule">
      <thead><tr><th>Chapters</th><th class="when">Read by</th></tr></thead>
      <tbody>
{sched_rows}
      </tbody>
    </table>""" if sched_rows else ""

    body = f"""  <article>
    <h1>Reading companions</h1>
    <p class="lede">Reference material for the slow reads at
    <a href="https://camscampbellreads.substack.com/">Cams Campbell Reads</a>.</p>

    <ul class="cards">
      <li><a href="anna-karenina-translations.html">Which translation of <em>Anna Karenina</em>
      should you read?</a><span>Nine English translations set against Tolstoy&rsquo;s Russian,
      passage by passage.</span></li>
      <li><a href="anna-karenina-characters.html">The characters of <em>Anna Karenina</em></a>
      <span>Every named character, grouped by family, without plot spoilers.</span></li>
    </ul>
{sched_html}
  </article>"""
    return page("Reading companions - Cams Campbell Reads",
                "Reference material for the slow reads at Cams Campbell Reads.",
                body)


# --------------------------------------------------------------------------- #

def main() -> int:
    ap = argparse.ArgumentParser()
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--sheet", help="Google Sheet id (fetches each tab as CSV)")
    src.add_argument("--local", help="path to a multi-tab CSV export")
    args = ap.parse_args()

    sheets = load(args)
    OUT.mkdir(parents=True, exist_ok=True)

    all_warnings: list[str] = []
    written: list[str] = []

    for name, builder in (
        ("anna-karenina-translations.html", build_translations),
        ("anna-karenina-characters.html", build_characters),
    ):
        content, warns = builder(sheets)
        all_warnings += warns
        if content:
            (OUT / name).write_text(content, encoding="utf-8")
            written.append(name)

    (OUT / "index.html").write_text(build_index(sheets), encoding="utf-8")
    written.append("index.html")

    for name in written:
        print(f"wrote site/{name}")
    for w in all_warnings:
        print(f"note: {w}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
