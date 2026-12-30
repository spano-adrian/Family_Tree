---
name: document-transcription
description: Transcribe a supplied genealogy document, record uncertain or illegible readings, and extract only source-supported fields.
---

# Document transcription

Use this procedure for one supplied document. Follow `AGENTS.md` and the
Document Analyst role instructions. Do not conduct external research as part
of transcription.

## Procedure

1. Confirm or request a stable source ID. Do not fabricate a catalog ID.
2. Identify the document type, language, date, and apparent origin only
   where visible or supplied. Mark unknown metadata as null.
3. Transcribe the source literally, preserving original spelling,
   punctuation, line order, and meaningful layout. Do not silently correct
   errors.
4. Mark uncertain readings as `[uncertain: reading]` and unreadable text as
   `[illegible]`. If a supplied transcription already contains uncertainty
   markers, preserve them exactly.
5. Keep literal transcription, any translation, and normalized values in
   separate fields. Normalize a date or name only when the source supports
   that interpretation; retain its literal form alongside it.
6. Extract only claims stated by the source. For absent or unreadable values,
   use null and list important absent fields under `not_recorded`.
7. Include a page, image, line, entry, or other locator for each claim when
   available. Identify source-described relationships as such; do not infer
   biological or legal relationships.
8. Return valid JSON using the output contract below. Note conflicts,
   limitations, and items requiring human review. Do not edit the original
   or update a family tree.

## Output contract

Return one JSON object with these keys:

- `source_id`: supplied stable ID, otherwise null.
- `document_type`, `language`: values supported by the source or supplied
  context, otherwise null.
- `literal_transcription`: exact transcription, including uncertainty
  markers.
- `translation`: separate translation when requested; otherwise null.
- `claims`: array of objects with `field`, `literal_reading`, `value`,
  `confidence`, `source_locator`, and `notes`. `confidence` is `clear`,
  `uncertain`, or `illegible`. Set `value` to null when the reading cannot
  be established.
- `not_recorded`: important requested fields not present in the source.
- `interpretation_limits`: conclusions the source does not establish.

Do not represent missing information as a guess, an empty-string fact, or
`N/A`. Preserve literal text even when a normalized value is also supplied.

## Sample check

Use the explicitly fictional files in `examples/` only. The fixture source ID
`S990001` is reserved for this exercise and is not a family-tree record.
Compare `sample-output.json` with `expected-reference.json`. The reference is
a human-reviewed baseline approved by the project owner on 2026-12-30. A
passing comparison preserves the literal source text, leaves the uncertain
surname and illegible occupation unresolved, lists absent fields, and makes
no unsupported relationship claim. This sample output is manually prepared
as a comparison fixture. A Document Analyst agent run on the sample on
2026-12-30 matched the reference exactly. This checks the text-based workflow
against the fixture; it does not test handwriting recognition or OCR
accuracy.
