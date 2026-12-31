# Research log

Record the question, sources actually consulted, search terms, access date,
results (including no results), evidence, conflicts, limitations, status,
and next action for each task. Clearly label fictional workflow exercises;
they are not family research.

## Workflow test: tracing Casey Example's fictional birth citation

- Date: 2026-12-30
- Type: Fictional workflow test; no real person or family is represented.
- Question: Can Casey Example's birth fact in the sample be traced to a
  source reference, and does the available source material verify the fact?
- Subject: Casey Example, `P000003` (test fixture only).
- Known facts:
  - [`people.csv`](../data/examples/people.csv#L4) records birth date
    `1928-06-02`, place ID `L000001`, and status `Possible`.
  - [`events.csv`](../data/examples/events.csv#L4) records birth event
    `E000003` for `P000003`, links place `L000001`, and cites `S000002`;
    status is `Possible`.
  - [`locations.csv`](../data/examples/locations.csv#L2) defines `L000001`
    as Sampletown, Exampleland.
- Sources checked:
  - [`sources.csv`](../data/examples/sources.csv#L3) describes `S000002`
    as a fictional birth-register entry and gives reference `Entry 2`.
  - [`family-sample.ged`](../data/examples/family-sample.ged#L36) records
    the same birth date and place and cites `S000002`, page `Entry 2`
    (lines 42-46).
- Search scope and terms: local fictional data files only; checked IDs
  `P000003`, `E000003`, `L000001`, `S000002`, and locator `Entry 2`. No
  external archive, website, or underlying register was searched or
  accessed.
- Results: the CSV and GEDCOM fixtures agree on the date, place, source ID,
  and citation locator. The source metadata has no original-file reference
  or source content.
- Evidence and limits: the test traces the sample's birth claim through
  person `P000003`, event `E000003`, and citation `S000002`, `Entry 2`. It
  verifies that the fixture contains this citation path, not that an
  underlying register supports the claim.
- Conflicts: none in the checked fixture fields.
- Conclusion: citation traceability passes for the fictional dataset. The
  birth claim itself remains `Possible`; no source verification or
  genealogical conclusion can be made without the cited record.
- Next action: resolve the open question below before treating the claim as
  supported; make no tree update.
