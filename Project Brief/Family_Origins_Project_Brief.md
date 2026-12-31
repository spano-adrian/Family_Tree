# Family Origins --- Project Brief

**Purpose:** Use this document as the starting brief for Claude Code (or
another coding agent) when building a family-history research project.

**Project name:** `family-origins`\
**Version:** 0.1 --- project foundation\
**Primary goal:** Build a reliable, expandable, evidence-based
family-history archive for the family, supported by AI agents and Python
automation.

------------------------------------------------------------------------

## 1. Project vision

We want to understand our family's origins and preserve the findings for
future generations.

Known starting point:

-   The paternal side is Italian.
-   The maternal side is British and Irish.
-   The exact towns, regions, surnames and ancestral connections are not
    yet established and must be researched rather than assumed.
-   The family wants to contribute information, memories, photographs
    and documents.
-   The project should eventually support a documented family tree,
    geographical and migration research, historical context, timelines
    and a family-history book.

This is a research project, not an exercise in generating plausible
ancestry. Accuracy, traceability and careful handling of uncertainty are
more important than how quickly the tree grows.

## 2. Core principles

All contributors and AI agents must follow these principles.

1.  **Evidence before conclusions.** Never invent people, relationships,
    dates, places, occupations or stories.
2.  **Cite every claim.** Every significant genealogical fact should
    link to one or more identifiable sources.
3.  **Keep facts separate from hypotheses.** A possible match must never
    silently become a confirmed relationship.
4.  **Preserve original material.** Keep original scans, photographs and
    transcripts. Never overwrite source files with edited versions.
5.  **Record uncertainty.** Use explicit confidence/research statuses
    and explain what remains unknown.
6.  **Avoid premature merging.** Similar names, dates or locations do
    not prove that two records refer to the same person.
7.  **Respect privacy.** Treat information about living people as
    private. Do not commit sensitive personal documents or identifying
    information to a public repository.
8.  **Keep the system portable.** Use open formats where practical and
    avoid dependence on one AI provider.
9.  **Human approval is required.** AI may propose changes, but must not
    automatically merge people or promote unverified claims into the
    verified family tree.
10. **Make research reproducible.** Record what was searched, where,
    when, by whom or which agent, and what was found.

## 3. Recommended technology

Start with a straightforward setup. Do not build an elaborate
self-hosted AI platform at the beginning.

  -----------------------------------------------------------------------
  Component               Initial choice          Responsibility
  ----------------------- ----------------------- -----------------------
  Source control          Git and GitHub          Version control for
                                                  code, instructions and
                                                  safe research metadata

  AI development          Claude Code             Help create and
  assistant                                       maintain the
                                                  repository, agents,
                                                  skills and scripts

  Genealogy application   Custom local-first       Local Tkinter editor
                          application (in progress) with SQLite; Gramps is
                                                  optional interchange only

  Automation              Python standard         CSV validation,
                          library                 conversion and reports;
                                                  assess local OCR
                                                  separately if needed

  Structured data         SQLite (selected)       Local database outside
                                                  Git; CSV/GEDCOM transfer

  Original archive        Private, backed-up      Original documents,
                          local folder or         photos, recordings and
                          approved private        scans
                          storage                 
  -----------------------------------------------------------------------

Do not add vector databases, complex agent frameworks, self-hosted
language models, web crawlers or server infrastructure unless a real
requirement emerges.

### Evaluated third-party tools

The detailed comparison and sources are recorded in
[`research/tool-evaluation.md`](../research/tool-evaluation.md). Current
decisions:

- The family has selected a custom local-first application with SQLite
  as its initial data store. Gramps is optional for interchange, not the
  canonical tree; do not synchronize or change the existing Gramps tree
  automatically.
- Keep CSV and GEDCOM as portable transfer formats. Do not store the
  SQLite database or original family records in Git.
- Tropy is the preferred candidate for a later local desktop trial to
  catalogue research photographs and notes. It does not replace the
  project-owned SQLite genealogy store.
  Before relying on it, verify photo paths, project backups and export
  using non-sensitive material. It has not been installed.
- Kraken is an optional local OCR/HTR candidate, not a current
  dependency. Its declared Python support excludes Python 3.15; only
  evaluate it in a separate compatible environment using a
  non-sensitive sample, with human review of all output.
- Use `awesome-genealogy` as a reference list only. Defer Gramps Web
  until family collaboration is needed; its frontend repository alone
  is not a complete service. Playwright is for future controlled web
  tests only. Do not adopt `genealogy_agent` or Open Browser at this
  stage.
- No candidate repository needs to be cloned or added to this workspace
  for the current workflow.

### Important repository privacy rule

The GitHub repository should be private. Even then, do not assume that a
private repository is an appropriate place for identity documents,
certificates, medical information, private correspondence or detailed
information about living relatives.

Initially, Git should contain:

-   Code and scripts.
-   Project instructions and agent definitions.
-   Blank templates and schemas.
-   Research methodology.
-   Non-sensitive research notes.
-   Carefully reviewed, non-sensitive derived data where appropriate.

Keep original family documents and sensitive records in a separate
private archive with backups. Use stable source IDs in the repository to
refer to those files without exposing them.

## 4. Initial repository structure

Create the following structure, but keep the first implementation small.
Add files only when they have a clear purpose.

``` text
family-origins/
├── README.md
├── AGENTS.md
├── PROJECT_BRIEF.md
├── .gitignore
│
├── agents/
│   ├── genealogist.md
│   ├── historical-researcher.md
│   ├── document-analyst.md
│   └── research-coordinator.md
│
├── skills/
│   ├── genealogy-research/
│   │   └── SKILL.md
│   ├── document-transcription/
│   │   └── SKILL.md
│   ├── source-verification/
│   │   └── SKILL.md
│   └── historical-context/
│       └── SKILL.md
│
├── data/
│   ├── templates/
│   │   ├── people.csv
│   │   ├── relationships.csv
│   │   ├── events.csv
│   │   ├── locations.csv
│   │   └── sources.csv
│   └── schemas/
│
├── research/
│   ├── research-log.md
│   ├── open-questions.md
│   ├── surname-research/
│   ├── italy/
│   ├── britain/
│   └── ireland/
│
├── scripts/
│   ├── README.md
│   └── tests/
│
├── reports/
│   ├── timelines/
│   ├── maps/
│   └── family-history/
│
└── private-archive-README.md
```

The actual private archive should live outside the Git repository unless
the family has explicitly chosen and secured an appropriate private
storage system.

## 5. Agent responsibilities

Start with four specialised agents. The project coordinator can be
introduced after the basic workflows are working.

### 5.1 Genealogist

**Mission:** Maintain a careful, evidence-based view of people, families
and relationships.

Responsibilities:

-   Review information supplied by family members.
-   Identify missing information needed to establish a relationship.
-   Propose research questions.
-   Compare records that may refer to the same person.
-   Flag possible duplicates and conflicting evidence.
-   Propose updates to the project database for human review.
-   Explain why a relationship is supported, uncertain or disputed.

Restrictions:

-   Never merge people automatically.
-   Never treat a matching surname as proof of kinship.
-   Never infer parentage solely from age, proximity or a shared
    location.
-   Do not change a person's status to verified without adequate
    evidence and human review.

### 5.2 Historical Researcher

**Mission:** Find and interpret relevant historical sources for the
Italian, British and Irish branches.

Responsibilities:

-   Search reputable archives, libraries, civil-registration resources,
    parish-record collections and historical databases.
-   Research place names, historical administrative boundaries and
    surname variants.
-   Identify relevant records and explain how to access them.
-   Research migration, occupations and historical events where evidence
    connects them to the family.
-   Keep a record of searches that produce no result.

Restrictions:

-   Distinguish an archive catalogue entry from the actual underlying
    record.
-   Do not claim to have accessed a record that was not available.
-   Do not present general historical context as proof of a specific
    family event.
-   Record the source, archive or database, collection, reference and
    access date whenever available.

### 5.3 Document Analyst

**Mission:** Turn family documents and images into carefully checked,
structured information.

Responsibilities:

-   Inspect scans and photographs.
-   Transcribe handwritten and printed documents.
-   Extract names, dates, locations, occupations and relationships.
-   Translate Italian, English and Latin where relevant.
-   Preserve original spellings and provide normalised forms separately.
-   Mark uncertain readings rather than guessing.
-   Link every extraction to a source ID and, where possible, a page or
    image location.

Restrictions:

-   Never silently correct an original spelling.
-   Use `[illegible]` or `[uncertain: ...]` where appropriate.
-   Separate a literal transcription from interpretation and
    translation.
-   Do not assume that OCR output is accurate; require visual checking
    for important fields.

### 5.4 Research Coordinator

**Mission:** Help the family organise and prioritise research.

Responsibilities:

-   Turn broad questions into specific research tasks.
-   Route tasks to the appropriate specialist agent.
-   Track unresolved questions and conflicting evidence.
-   Identify duplicated research.
-   Summarise findings with source references.
-   Recommend the next useful action.

Restrictions:

-   The coordinator does not make unsupported genealogical conclusions.
-   It must not hide disagreements between sources.
-   It must distinguish completed research from proposed next steps.

## 6. Reusable research skills

Skills should describe repeatable procedures, not merely broad roles.

### `genealogy-research`

A standard procedure for investigating one person or one proposed
relationship:

1.  Record the question and what is already known.
2.  Identify known names, variants, dates, places and relatives.
3.  List the evidence already available.
4.  Identify the most relevant next records to search.
5.  Search sources and record both positive and negative results.
6.  Compare the findings and identify conflicts.
7.  State what the evidence establishes and what it does not.
8.  Propose the next research action.

### `document-transcription`

A procedure for processing a historical document:

1.  Assign or confirm a source ID.
2.  Identify document type, language, date and apparent origin.
3.  Create a literal transcription.
4.  Mark uncertain or illegible sections.
5.  Create a separate translation if needed.
6.  Extract structured fields without losing the original text.
7.  Record page, image or line references where possible.
8.  Have a human review important extracted facts.

### `source-verification`

A procedure for assessing evidence:

1.  Identify the source creator and record type.
2.  Determine whether it is an original record, contemporary copy, later
    transcript, index or family recollection.
3.  Consider how close the source is to the event.
4.  Check whether the source directly supports the claim.
5.  Compare it with independent sources.
6.  Record contradictions and limitations.
7.  Assign a research status, with a written reason.

### `historical-context`

A procedure for explaining the period and place in which an ancestor
lived:

1.  Establish the person's documented dates and locations.
2.  Identify the relevant historical period and administrative
    boundaries.
3.  Find reputable historical sources.
4.  Separate general context from facts specific to the family.
5.  Explain uncertainty and avoid filling gaps with invented stories.
6.  Cite the sources used.

## 7. Data model

Use stable IDs. Do not use a person's name as their unique identifier.

Suggested ID formats:

-   Person: `P000001`
-   Relationship: `R000001`
-   Event: `E000001`
-   Location: `L000001`
-   Source: `S000001`

### People

Suggested fields:

``` text
person_id
primary_name
given_names
surname
name_variants
sex_or_recorded_gender
birth_date
birth_date_precision
birth_place_id
death_date
death_date_precision
death_place_id
notes
research_status
created_at
updated_at
```

Do not force a value where it is unknown. Use blank or an explicit
unknown value rather than guessing.

### Relationships

Suggested fields:

``` text
relationship_id
person_1_id
person_2_id
relationship_type
start_date
end_date
research_status
notes
```

Use clear relationship types such as parent-child, spouse or partner. Do
not infer biological relationships where the source only establishes a
social, adoptive or legal relationship.

### Events

Suggested fields:

``` text
event_id
person_id
event_type
event_date
date_precision
location_id
description
source_ids
research_status
```

Examples include birth, baptism, marriage, residence, occupation,
migration, military service and death.

### Locations

Suggested fields:

``` text
location_id
place_name
historical_name
modern_name
country
region
latitude
longitude
valid_from
valid_to
notes
```

Historical place names and changing borders should be retained, not
overwritten with modern names.

### Sources

Suggested fields:

``` text
source_id
source_type
title_or_description
creator_or_archive
collection
reference_number
record_date
repository_or_url
access_date
original_file_reference
page_or_image_reference
transcription_status
reliability_notes
```

Avoid putting private document URLs or sensitive file paths into public
or shared repository data.

## 8. Research status and confidence

Use these statuses consistently:

  -----------------------------------------------------------------------
  Status                              Meaning
  ----------------------------------- -----------------------------------
  Verified                            Adequately supported by reliable
                                      evidence and reviewed by a person

  Probable                            Strong supporting evidence, but an
                                      important confirmation is missing

  Possible                            Plausible lead requiring further
                                      investigation

  Disputed                            Conflicting evidence or a material
                                      contradiction

  Rejected                            Investigated and found unsupported
                                      or contradicted
  -----------------------------------------------------------------------

A status is not a mathematical probability. Always provide a short
explanation and link to the evidence.

Keep two concepts separate:

-   **Source reliability:** How trustworthy is the record for the fact
    being assessed?
-   **Research status:** How well is the particular claim established?

A source can be reliable for one detail and weak for another. For
example, a death record may reliably establish a death date but contain
an inaccurate age.

## 9. Geographical research strategy

The family has three initial research directions. Do not assume a
particular region or town until family evidence identifies it.

### Italy --- paternal line

Investigate:

-   Civil registration records (`Stato Civile`).
-   Birth, marriage and death records.
-   Parish registers and church archives.
-   Municipal archives (`Comune`).
-   Military and conscription records where relevant.
-   Historical residence and migration records.
-   Historical spelling and surname variants.

Research should account for differences in record availability by
region, locality and period.

### Britain --- maternal line

Investigate:

-   General Register Office and civil registration records.
-   Census records.
-   Parish registers.
-   Local county and municipal archives.
-   Wills, probate and land records.
-   Migration and military records where relevant.

Clarify whether a record relates to England, Scotland, Wales or Northern
Ireland, because record systems and access arrangements differ.

### Ireland --- maternal line

Investigate:

-   Civil registration.
-   Catholic and Church of Ireland parish registers.
-   Census records.
-   Griffith's Valuation and other land or valuation records.
-   Wills and probate records.
-   Local and national archives.
-   Historical townland and county information.

Take care with the distinction between the island of Ireland, the
Republic of Ireland and Northern Ireland when recording historical and
modern locations.

## 10. Research workflow

Use this workflow for each research question.

``` text
Family memory or existing document
              |
              v
       Create a research question
              |
              v
       Identify known evidence
              |
              v
      Search relevant collections
              |
              v
   Capture source and record details
              |
              v
     Transcribe and extract facts
              |
              v
      Compare independent evidence
              |
              v
      Human review and decision
              |
       +------+------+
       |             |
       v             v
   Supported      Unresolved
       |             |
       v             v
Update tree     Log next question
and cite source
```

For every research task, record:

-   Research question.
-   Person or relationship being investigated.
-   Known facts before the search.
-   Sources and collections searched.
-   Search terms and name variants.
-   Date of search.
-   Results, including no-result searches.
-   Evidence found.
-   Contradictions or limitations.
-   Current conclusion and status.
-   Next action.

## 11. Initial implementation milestones

Build in small stages. Do not attempt to implement all agents and
automation at once.

### Milestone 1 --- Repository foundation

-   Create the repository and directory structure.
-   Add `README.md`, `AGENTS.md` and `.gitignore`.
-   Add privacy and evidence-handling rules.
-   Add blank CSV templates and a short data dictionary.
-   Confirm that no private archive files are being tracked by Git.

**Acceptance criteria:** A family member can understand the project
purpose, repository layout and privacy rules.

### Milestone 2 --- First manual family dataset

-   Create a small set of test people and relationships using fictional
    data.
-   Add example events, locations and sources.
-   Define how missing and uncertain values are represented.
-   Test importing or transferring a small dataset into Gramps.

**Acceptance criteria:** The data model can represent people,
relationships, events and sources without relying on names as unique
IDs.

### Milestone 3 --- First AI workflow

-   Create the Document Analyst agent.
-   Create the document-transcription skill.
-   Test it on a non-sensitive sample document.
-   Require structured output and source references.
-   Compare its transcription with a human-reviewed version.

**Acceptance criteria:** The workflow preserves original text, flags
uncertainty and does not invent missing fields.

### Milestone 4 --- Research and verification

-   Create the Genealogist and Historical Researcher agents.
-   Add the genealogy-research and source-verification skills.
-   Test a single research question from beginning to end.
-   Add the research log and open-questions register.

**Acceptance criteria:** A finding can be traced from a family-tree fact
to its supporting source.

### Milestone 5 --- Useful automation

Only after the manual workflow is understood:

-   Add Python validation for IDs and relationships.
-   Add CSV import/export helpers.
-   Evaluate optional document metadata or OCR tools only when a
    demonstrated need exists; test with non-sensitive material first.
-   Generate basic timelines and reports.

**Acceptance criteria:** Automation saves time without silently changing
or inventing genealogical facts.

### Milestone 6 --- Expansion

Build the selected local-first database in small, reviewable steps:

-   Add a versioned SQLite schema for people, relationships, events,
    locations, sources and source locators.
-   Store the database outside the repository and refuse database paths
    inside the Git worktree.
-   Import only validated CSV data into an empty database; test first with
    the fictional examples. Do not automatically import private family
    records or alter the existing Gramps tree.
-   Provide a basic local desktop editor for reviewed add/edit operations
    and source links; no record deletion is available. Keep CSV/GEDCOM
    export and change history as later steps.
-   Generate an offline, read-only HTML atlas outside the repository from
    the local SQLite database. Include relationship-based ancestor charts,
    timelines, structured profiles and source citations. Do not include
    original local file paths or make automatic network requests.
-   A research coordinator agent.
-   More advanced document processing, such as a locally evaluated OCR
    tool, if it improves a documented workflow.
-   Maps and migration visualisations.
-   Expand the local editor after family testing. Any server or other
    network access requires a separate security review.
-   Reconsider Gramps Web only if collaboration becomes a real requirement
    and the complete backend can be secured.
-   Browser automation such as Playwright only for controlled testing
    of a web interface, not autonomous family-history research.
-   Local models for privacy-sensitive processing.
-   A documented family-history book.

**Acceptance criteria:** The database initializes idempotently outside
the repository, preserves stable IDs and claim-to-source locators, rejects
invalid references and duplicate imports, and passes tests using only
fictional data. The offline report does not write to the database, invent
missing ancestors, or expose local source-file paths.

## 12. Instructions for Claude Code

When working in this repository, follow these instructions:

1.  Read `PROJECT_BRIEF.md` and `AGENTS.md` before proposing
    implementation changes.
2.  First inspect the existing repository. Do not overwrite or
    restructure existing work without explaining why.
3.  Work incrementally, one milestone or clearly scoped task at a time.
4.  Explain the purpose of new files and dependencies in straightforward
    language.
5.  Prefer simple, readable Python over unnecessary frameworks.
6.  Use standard formats and keep data portable.
7.  Include tests for scripts that validate or modify data.
8.  Never use real family information as test data. Use clearly
    fictional examples.
9.  Do not add credentials, API keys, personal documents or secrets to
    Git.
10. Do not automatically modify the confirmed family tree based on
    AI-generated suggestions.
11. When external research is performed, provide source names, URLs or
    archive references and access dates. Never imply that a source was
    checked if it was not.
12. Clearly distinguish implemented functionality from proposed
    functionality.
13. Before adding a dependency, explain what it does and why it is
    needed.
14. If a requirement is ambiguous, ask a focused question rather than
    making a consequential assumption.
15. At the end of each task, report:
    -   What changed.
    -   Which files were created or modified.
    -   How to run or test the result.
    -   Any limitations or outstanding decisions.
    -   The recommended next step.

## 13. First task to give Claude

After placing this document in the root of a new `family-origins`
repository, use the following prompt:

> Read `PROJECT_BRIEF.md` and use it as the project's requirements
> document.
>
> I want to build this project incrementally using Claude Code, GitHub
> and Python. Do not build the entire system in one go.
>
> First, inspect the repository and propose the smallest useful
> foundation for Milestone 1.
>
> Create or propose:
>
> 1.  A clear `README.md`.
> 2.  A root `AGENTS.md` with concise instructions that Claude Code
>     should follow in future sessions.
> 3.  A safe `.gitignore` that excludes private family documents, local
>     configuration, secrets and generated files.
> 4.  The initial directory structure.
> 5.  Blank data templates and a short data dictionary only if they
>     belong in Milestone 1.
>
> Explain each file and any important design decisions. Do not invent
> family information. Do not add unnecessary dependencies. Do not create
> agents, complex Python automation or a database yet.
>
> Finish by giving me the exact commands to initialise Git, create the
> first commit and push to a new private GitHub repository. Do not push
> anything or perform external account actions without asking me first.

------------------------------------------------------------------------

## 14. Definition of success

The project is successful when the family can:

-   Add and maintain people and relationships.
-   Attach every important claim to identifiable evidence.
-   Find original documents without losing them.
-   Understand which information is confirmed and which is uncertain.
-   Search and investigate Italian, British and Irish ancestry.
-   Use AI to reduce repetitive work without surrendering control of
    conclusions.
-   Export the family tree and preserve the archive independently of any
    one platform.
-   Produce a clear, engaging history that future generations can
    continue.

**The guiding idea:** Build a trustworthy family archive first, then
make it increasingly intelligent.
