# Data files

CSV templates and examples were the initial portable data model. The
selected working store is now local SQLite, using
[`family_origins.sql`](./family_origins.sql). Keep the database outside this
repository; the initialization, fictional-example import, editor, and
offline-report commands are documented in
[`../scripts/README.md`](../scripts/README.md#local-sqlite-store).
No real family data is included in the examples or automatically imported.

## Templates and examples

`templates/` contains the CSV headers for the initial data model.
`examples/` contains a fictional three-person family, its supporting
fictional sources, and a GEDCOM file for import testing. The sample is not
family research and must not be treated as evidence about real people.

Use the stable IDs in the CSV files to link records. Names are descriptive
fields, never identifiers. IDs are unique within their record type:

| Record | ID format | Foreign-key fields |
| --- | --- | --- |
| Person | `P000001` | `birth_place_id`, `death_place_id` |
| Relationship | `R000001` | `person_1_id`, `person_2_id`, `source_ids` |
| Event | `E000001` | `person_id`, `location_id`, `source_ids` |
| Location | `L000001` | — |
| Source | `S000001` | — |

`source_ids` is a semicolon-separated list of source IDs. It is included on
relationships as well as events so that evidence for a relationship can be
identified directly.

The birth and death fields on a person are summary values. Record a
corresponding event when the fact is known, and attach its supporting source
IDs to that event.

## Missing and uncertain values

- Leave a field empty when the value is unknown or has not been recorded.
  Do not use guessed values, `N/A`, or a person's name in place of an ID.
- Enter dates in ISO format (`YYYY-MM-DD`) when the full date is known.
  For partial dates, use the known part (for example, `1900`) and describe
  its precision in `date_precision` or the corresponding `*_date_precision`
  field.
- Use `date_precision` values `exact`, `year`, `month`, `circa`, `before`,
  `after`, or `range`. Leave it blank if the date is blank. A range is
  written as `start/end` in the date field.
- Use `research_status` values `Verified`, `Probable`, `Possible`,
  `Disputed`, or `Rejected`, as defined in the project brief. Add a note
  explaining uncertainty, conflicts, or why a claim is not yet verified.
- Preserve uncertain original readings in `notes` (for example,
  `[uncertain: ...]`); do not silently normalise them into a fact.

## Historical Gramps import check

This documents the Milestone 2 transfer test. Gramps is now optional
interchange, not the canonical working tree.

The CSV files were the project's initial data model; SQLite is now the
selected working store and CSV remains a portable transfer format. The companion
`examples/family-sample.ged` is a GEDCOM 5.5.1 transfer fixture, not a
round-trip replacement for the CSVs. GEDCOM does not preserve every project
field (including the research-status vocabulary and all project IDs).

1. Use a new, empty test tree in Gramps Desktop, or a disposable tree in a
   running Gramps Web installation.
2. Import `examples/family-sample.ged` using Gramps' GEDCOM import.
   Gramps Web lists `.ged` as a supported format; its frontend requires the
   separate Gramps Web API and an account permitted to import.
3. Review the import preview/report and confirm the three people, their
   family, two birth events, a marriage, a residence, and four source
   records. Do not import the fixture into a real family tree.

The Gramps Web source clone is frontend code only; it is not a running
instance or the API needed to perform an import from this workspace.

## Manual import check

The fictional GEDCOM was imported into a separate `Milestone 2 Test` tree in
Gramps Desktop 6.0.8 on 2026-12-30. User-provided screenshots show 3 people,
their family relationships, 4 events (two births, a marriage, and a
residence), and 4 source records. The visible dates, place, and fictional
source labels match the fixture.

A citation-list screenshot also shows five citation records with page labels
matching the fixture: `Entry 1` twice, `Entry 2` once, and `Household 1`
twice. This confirms the expected citation records and locators are present.
An event-detail screenshot confirms the Ada birth event is linked to the
fictional Ada birth-register source at `Entry 1`. The screenshots do not
show the remaining citation-to-event/family links. The user subsequently
confirmed that the remaining citations are correct: Casey's birth
(`Entry 2`), the marriage (`Entry 1`), and Bruno's residence and family
relationship (`Household 1`).

Gramps assigned its own internal record IDs. The GEDCOM fixture remains a
transfer test, not a round-trip backup of every project field. The SQLite
database is the selected working store; CSV remains a portable import/export
format, with export support to be added before relying on it for migration.

## Validation and timeline tools

The read-only Python validator, CSV helpers, and event timeline are
documented in [`../scripts/README.md`](../scripts/README.md). By default,
they use only the fictional examples. The validator checks IDs and
references but does not establish that a source supports a genealogical
claim. The timeline lists recorded events only and does not change the
family-tree data.
