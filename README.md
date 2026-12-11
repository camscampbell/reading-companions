# Reading companions

Static reference pages for [Cams Campbell Reads](https://camscampbellreads.substack.com/),
generated from the *Anna Karenina Translation Comparison* Google Sheet.

The Sheet stays the place you type. This repository turns it into pages that are
readable on a phone, findable by search engines, and typeset like the instalment PDFs.

| Page | Built from | Serves the query |
|---|---|---|
| `anna-karenina-translations.html` | `Translation Comp` tab | "which translation of Anna Karenina should I read" |
| `anna-karenina-characters.html` | `Characters` tab | "Anna Karenina characters list" |
| `index.html` | `Schedule` tab | the hub, plus the reading schedule |

## Running it

```bash
# from the live Sheet
python3 build.py --sheet 1_Vdzi6Bb-XCLSXEPSIg_FyWNku1TBt0dvSu126cqiUE

# from a downloaded multi-tab export, for working offline
python3 build.py --local data/anna-karenina-export.csv
```

`data/` is gitignored. The export holds every passage across every translation, so it
stays out of this public repository; download it from the Sheet (File → Download →
Comma-separated values) when you want to build offline.

Output lands in `site/`. No dependencies beyond the Python standard library.

## Deploying

`.github/workflows/build.yml` rebuilds nightly, on every push to `main`, and on demand
from the Actions tab. It deploys straight to GitHub Pages — the built HTML is never
committed.

One-time setup: in the repository's **Settings → Pages**, set the source to
**GitHub Actions**. The Sheet must be viewable by anyone with the link, which it already is.

## The two control columns

Both are in the Sheet now. The build works without either, but the page is much stronger
with the first and much safer with the second.

**`Commentary`** (column L) — a sentence or two per passage on what the comparison reveals. This is
the part that makes the page worth reading and worth linking to; a bare table of
renderings is data, not an argument. Without this column the passages render as
comparisons alone.

**`Publish`** (column M, currently `yes` on all ten rows) — `yes` on the rows that should appear publicly. With the column present,
only those rows are built; without it, every row is published. This is how you keep the
full working set private while a curated selection goes on the open web.

## Notes

- Translator columns are detected automatically: any column after `Russian` that isn't
  one of the known meta columns is treated as a translation, with the year read from
  trailing brackets. Adding a translator to the Sheet needs no code change.
- Passage locations in the form `1, I` render as "Part One, Chapter I". Anything the
  parser doesn't recognise is passed through untouched rather than guessed at, and the
  build prints a note. One such note is live now: the last row reads `1, XXIIII`, which
  is probably meant to be `1, XXIV`.
- Repeated locations are numbered — three rows marked "First page" become
  "First page (1)" to "(3)" — so every passage has a stable `#anchor` you can deep-link
  from a Substack instalment.
- Quotations are short and attributed, and the footer records that rights remain with
  the translators and publishers. Garnett (1901) and the Maudes (1918) are old enough to
  be out of copyright or close to it; the later translations are not. Keeping the public
  selection small and surrounding it with your own commentary is both the stronger
  fair-dealing position and the better page. This is not legal advice.
