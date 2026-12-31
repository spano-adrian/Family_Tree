# Data tools

These small Python tools use only the standard library. The validation and
timeline commands use the fictional examples by default and never change the
input CSV files.

Run from the repository root:

```powershell
python scripts\validate_data.py
python scripts\timeline_report.py
python -m unittest discover -s scripts\tests -t .
```

If `python` opens the Microsoft Store instead of running Python, use the
installed `python.exe` directly.

## CSV helpers

`csv_io.py` provides `read_csv` and `write_csv` for UTF-8 CSV files. The
reader reports malformed rows and duplicate columns. The writer refuses to
replace an existing file unless its caller explicitly passes
`overwrite=True`.

## Dataset validation

`validate_data.py` checks CSV headers against `data/templates/`, stable ID
format and uniqueness, person/place/source references, self-relationships,
research statuses, and supported date/precision combinations. It reports
errors and exits nonzero; it does not repair or rewrite data.

Optional `--data-dir` and `--templates-dir` arguments allow validating a
separate dataset against the project templates. Review the target paths
before running the command.

## Event timeline

`timeline_report.py` validates the dataset first, then writes a CSV timeline
of the explicitly recorded rows in `events.csv`, joined with their person
and place labels. It sorts by the recorded date and keeps the original date,
precision, status, and source IDs. It does not infer events from
relationships or add historical conclusions.

The report goes to standard output by default. `--output` writes a new file
and refuses to replace an existing file. Use `--overwrite` only when
replacing that specific report is intended; project data and template CSVs
are protected even when `--overwrite` is supplied.

## Local SQLite store

`family_db.py` initializes the versioned schema in
[`data/family_origins.sql`](../data/family_origins.sql) and imports a
validated CSV dataset into an empty database:

```powershell
python scripts\family_db.py init
```

On Windows the default database is
`%LOCALAPPDATA%\FamilyOrigins\family-origins.sqlite3`; other systems use
their standard per-user application-data directory. Use `--db-path` to
choose another path outside the repository. The script refuses paths inside
the Git worktree, does not overwrite an existing database, and refuses a
CSV import when any project data is already present.

The SQLite file is not encrypted by this project. Protect it using the
device's account and disk-encryption controls, keep backups in approved
private storage, and do not upload it or original records to a hosted
service.

CSV import requires explicit `--db-path` and `--data-dir` arguments so the
fictional examples cannot accidentally seed the default family database.
Imports are validated before writing, run in a transaction, and store source
links in separate tables so each event or relationship can have its own
source and locator. No private archive files are read.

## FamilySearch updates

`gedcom_import.py` brings in changes from a new FamilySearch GEDCOM export.
First preview them, then save:

```powershell
python scripts\gedcom_import.py "path\to\new export.ged"
python scripts\gedcom_import.py "path\to\new export.ged" --apply
```

It compares the new export with the last one imported, which is kept next to the
database as `familysearch-last-import.ged`. Only changes made on FamilySearch are
proposed. Where a value was corrected locally, the local value stays and the
difference is listed. Nobody is deleted: people and parent links missing from
the new export are only reported.

People are matched by FamilySearch ID. A new profile that resembles someone
already recorded stops the import until you choose `--same-as FSID=P000001` or
`--new-person FSID`. The import runs on a temporary copy; `--apply` then
backs up the database, saves the result and writes an `import-report` text
file beside it. Rebuild the atlas afterwards. For a database that already
contains an export but has no recorded starting point, run once with
`--start-from`. Notes, media and source records inside the export are not
imported.

## Local desktop editor

Run the Tkinter editor with:

```powershell
python scripts\family_app.py
```

It opens the same local database and supports adding/editing people,
relationships, events, locations and sources, plus adding/editing source
links with page or image locators. It does not start a web server, access
the network, merge people, or delete records. Blank optional fields are
cleared when a record is saved. The first version has no change history or
undo; back up the SQLite file before substantial edits. CSV/GEDCOM export
has not been implemented yet.

## Offline family atlas

Generate a read-only HTML snapshot from the local SQLite database:

```powershell
python scripts\family_web.py
```

The report is written to
`%LOCALAPPDATA%\FamilyOrigins\family-atlas.html` and can be opened directly
in a browser. Use `--open` to open it after generation, or `--output` to
choose another path outside the repository. Re-running the command refreshes
this generated report but will not replace an unrelated existing file.

The atlas includes landscape and portrait ancestor pedigrees, a fan chart,
a date-precision-aware timeline grouped by decade and filterable by person
and event type, structured individual profiles, and source/citation details.
Sources can be filtered by type and show links to people connected to cited
records. Its desktop navigation rail becomes a fixed bottom
tab bar on narrow screens. The tree view has global person search, a selected
person detail panel (shown as a bottom sheet on mobile), and ID-only hash
routes for browser Back, Forward, and reload. Charts support keyboard/touch
scrolling, bounded zoom, fit-to-screen and centre-on-focus controls. In the
pedigree, the round arrow beside an ancestor shows or hides that person's own
ancestors, and the children button lists their recorded children. Changing the
generations menu or the centre person clears branches opened by hand. The person
panel shows only vitals, events and a collapsed family list; sources, notes and
relationship statuses are in the full profile. Events with the status Rejected
stay in the database but are left out of the report. Recently
focused people are available as breadcrumbs once there is more than one. Charts
open fitted to the available space; on phones the pedigree opens beside the focus
person at a readable size. Fan-chart labels follow the rings and fit their sectors;
hovering or keyboard-focusing a person reveals full recorded facts and status.
Pedigrees label recorded generations and use curved connectors. The interface
uses local system-font fallbacks and offers Light, Dark, and System themes
without loading external assets. Family-facing text avoids internal record
IDs; generation details, the local database and refresh command are in the
"About this report" disclosure. It draws only recorded parent-child
relationships:
missing ancestors are not invented, and relationship types are not
reinterpreted. Profiles summarize recorded facts and keep uncertainty visible.
The report is a snapshot and must be regenerated after research edits. The
pedigree renderer uses locally vendored family-chart 0.9.0 and
D3 7.9.0; the fan chart remains custom. The display adapter does not assign
gender or parent roles. Single-parent placeholders are disabled, and branches
with cycles, repeated ancestors, or more than two recorded parents use the
existing pedigree renderer instead. Version and license details are in
[`web/vendor/README.md`](../web/vendor/README.md).

The HTML contains private family data, so keep it outside Git and protect it
like the SQLite database. It is generated locally, uses no server, external
scripts, fonts, or automatic network requests. Its vendored chart assets are
embedded into the generated file, and original local file paths are excluded.
Public HTTP(S) source links are shown as links that only access the network
if you choose to open them.

Design references: Gramps Web's chart layout separates ancestor and
descendant layouts and exposes both portrait and landscape orientations
([tree layout source](https://github.com/gramps-project/gramps-web/blob/main/src/charts/layout/treeLayout.js)).
The repository is AGPL-3.0-or-later; it was inspected as a design reference
only, and no Gramps Web code is included. The page also follows relevant
WCAG 2.2 practices for keyboard access, text alternatives, visible focus,
and not relying on color alone ([W3C overview](https://www.w3.org/WAI/standards-guidelines/wcag/),
accessed 2026-12-30). This is not a formal WCAG conformance claim.

### Photos, portraits and stories

The atlas also reads a private media folder: `Pics_Bio_Maps` beside this
repository, or the folder given with `--media-dir`. `--no-media` leaves it out.
Photos need Pillow (`python -m pip install Pillow`); nothing else does. The
folder is never changed. The atlas embeds smaller copies without camera
metadata such as GPS position.

- `photos.csv` has the columns `file,people,caption,date,place`. `people` is one
  or more person IDs separated by spaces, `date` is `2018`, `2018-12`,
  `2018-12-18` or `c. 2018`, and `place` matches a place name in the database if
  the photo should appear on the map. Photos not listed here are ignored.
- `portraits.csv` has the columns `person,file,x,y,size`: the centre of the face
  and the width of the square, as percentages of the photo.
- A story is any `.md` file that starts with `Person: P000001` and an optional
  `Title:` line, then a blank line and plain paragraphs. Other `.md` files are
  ignored.

A wrong person ID, missing photo or bad date stops the build with a message
that names the row. Timeline entries belong in the database as events; the
`_Template/Timeline.csv` form in the media folder is a way for relatives to
write them down, not an automatic import.

### Map

Places with coordinates appear on the map. `modern_name` is the label, and
places with the same coordinates become one stop. A location whose notes start
with `Country only` gets a dashed marker. Lines join each person's recorded
places in date order and do not claim a route.

### Public web page

```powershell
python scripts\family_web.py --public
```

This writes `docs/index.html`, the page GitHub Pages serves, with everyone's
details, photos and stories. Anyone can open it, and Git keeps every version
that is pushed, so tell relatives this before they share something. To show
someone by name only, add their ID: `--name-only P000018`. That also leaves out
photos they are listed in.

In the repository settings, under Pages, choose "Deploy from a branch", `main`
and `/docs`.

## Deliberately deferred

- No document metadata extractor is included yet: the existing source
catalogue captures the needed metadata, and there is no demonstrated
requirement to process original documents automatically.
- OCR was explored on a fictional handwritten page using local Foxit
PhantomPDF; the clear first name was not searchable in the OCR output. This
is not an accuracy benchmark, and OCR output still requires human review.
- The timeline is a report, not a family-tree update or evidence assessment.
