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
