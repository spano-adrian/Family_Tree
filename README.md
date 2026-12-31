# Family_Tree
Spano/Adami family Tree documentation and research project

## Project guidance

Read [AGENTS.md](./AGENTS.md) before working in this repository. Keep
original family records outside the repository; only use fictional examples
for tests. See the [project brief](./Project%20Brief/Family_Origins_Project_Brief.md)
for research principles and milestone scope.

## Milestone 2 sample data

The files in [`data/examples/`](./data/examples/) are a small, entirely
fictional dataset for exercising the data model and testing a Gramps import.
They do not describe the Spano/Adami family or any real people. See
[`data/README.md`](./data/README.md) for field definitions, uncertainty rules,
and import instructions.

## Milestone 3 document analysis

The [Document Analyst agent](./.github/agents/document-analyst.agent.md)
uses the [document-transcription skill](./skills/document-transcription/SKILL.md).
Its fictional sample and human-reviewed reference are under
`skills/document-transcription/examples/`. A Document Analyst agent run
matched the approved reference. A local Foxit PhantomPDF English OCR pass
was also tried on a fictional handwritten page. Visual review showed a
clear first name, but searching the OCR text for it found no match. This is
one exploratory negative result, not a validated OCR accuracy benchmark;
the OCR output should not be treated as a transcription without human review.

## Milestone 4 research and verification

The [Genealogist](./.github/agents/genealogist.agent.md) and
[Historical Researcher](./.github/agents/historical-researcher.agent.md)
follow the [genealogy-research](./skills/genealogy-research/SKILL.md) and
[source-verification](./skills/source-verification/SKILL.md) workflows.
The [research log](./research/research-log.md) records a test tracing the
fictional Casey Example birth claim through the CSV data and GEDCOM citation
to source `S000002`, `Entry 2`. The
[open-questions register](./research/open-questions.md) records that the
underlying source content is unavailable, so the claim remains `Possible`.
No real-family research or tree changes were made in this test.

## Milestone 5 data tools

The standard-library [Python tools](./scripts/README.md) provide CSV
reading/writing, read-only ID and relationship validation, and a
source-linked event timeline. They default to fictional sample data and do
not update family-tree records. OCR remains experimental, and automated
document metadata extraction is deferred until a need is established.

## Milestone 6 local database

The project uses a custom, local-first SQLite store and Tkinter
desktop editor. The
[versioned schema](./data/family_origins.sql) and
[database commands](./scripts/README.md#local-sqlite-store) keep the
database outside the repository and support a validated import of the
fictional CSV examples. The working database is kept locally,
not in Git. With the family's agreement, the finished atlas is published from
`docs/index.html` as a public web page. The read-only
[offline family atlas](./scripts/README.md#offline-family-atlas) presents
responsive navigation, touch/keyboard-scrollable and zoomable pedigree/fan
charts, a selected-person detail panel, timelines, structured profiles, and
source links without a web server or automatic network requests. The
editor supports add/edit and source-link management; deletion, change
history, and CSV/GEDCOM export remain later steps. Gramps is optional for
interchange and is no longer the canonical tree. The offline atlas uses
vendored `family-chart` for standard ancestor pedigrees and keeps the custom
fan chart; its display adapter does not infer gender or parent roles.

## Evaluated research tools

The [tool evaluation](./research/tool-evaluation.md) records the earlier
third-party review; the family's later decision is to use a custom
SQLite-backed store, with CSV and GEDCOM retained for portability.
Tropy is a candidate for a later local desktop trial to catalogue research
photos; Kraken is an optional local OCR/HTR candidate, but it is not
compatible with the current Python 3.15 environment. Gramps Web is not
selected; reconsider it only if collaboration becomes necessary. Playwright
is reserved for controlled web testing. No external repository has been
integrated; the existing Gramps Web frontend clone is separate from this
project. Originals and sensitive family records remain outside Git.
