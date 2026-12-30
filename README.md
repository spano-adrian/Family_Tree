# Family Tree

Documentation and research project for the Spano/Adami family tree. It
organises genealogical evidence and preserves findings for future
generations. Accuracy, traceability, privacy, and clearly recorded
uncertainty take priority over expanding the tree quickly.

## Getting started

1. Read the [project brief](Project%20Brief/Family_Origins_Project_Brief.md)
   for the project goals, research methods, and data model.
2. Follow [AGENTS.md](AGENTS.md) when contributing or using an AI assistant.
3. Use the blank CSV files in [data/templates](data/templates/) as the
   starting point for non-sensitive research data. See the
   [data dictionary](data/README.md) before adding records.
4. Keep original family material in a separate, private archive outside this
   repository. See [private-archive-README.md](private-archive-README.md).

## Repository layout

- `Project Brief/` — project goals, principles, and proposed data model.
- `data/templates/` — blank CSV templates for people, relationships, events,
  locations, and sources.
- `data/examples/` — a small, clearly fictional example dataset for testing
  the data model.
- `data/README.md` — field definitions and conventions for the templates.
- `research/` — guidance for recording safe, evidence-based research notes.
- `AGENTS.md` — working, evidence, and privacy rules for contributors and
  AI assistants.
- `private-archive-README.md` — guidance for keeping original records
  separate from Git.

## Privacy and evidence

Do not commit private family documents, details about living people, secrets,
or identifying information that the family has not approved for sharing.
The repository's ignore rules are a precaution, not a guarantee: review
`git status` and every file before committing.

Do not invent or infer genealogical facts. Record the source for each
significant claim, distinguish evidence from hypotheses, retain
contradictions, and leave unknown values blank. AI-generated suggestions
require human review and must never automatically change a confirmed tree.

## Current scope

This repository provides the project brief, Milestone 1 foundation, and a
fictional Milestone 2 example dataset. It does not yet contain a structured
family dataset, research automation, agents, or a database.
