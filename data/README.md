# Data templates and conventions

The CSV files in `templates/` are blank starting points, not a dataset. Keep
the files UTF-8 encoded with the header row unchanged. Do not enter private
details about living people or paths to private records.

## General conventions

- Use stable IDs rather than names as identifiers: `P000001` for people,
  `R000001` for relationships, `E000001` for events, `L000001` for locations,
  and `S000001` for sources.
- Leave unknown values blank. Do not guess or use a blank value to imply
  that a fact was checked and found absent.
- A blank means that the value is unknown or not recorded in the current
  research; it does not mean that an event did not happen. Do not put
  `unknown`, `N/A`, or a guessed value into a date or place field. Record a
  meaningful limitation or uncertainty in `notes` or the event description.
- Use `YYYY-MM-DD` for a complete date. In people and events, use the
  available precision field for a date recorded only to the month or year.
  For other fields without a precision column, leave an incomplete date
  blank and preserve the source wording in notes.
- Preserve original spellings. Record a normalised form separately only
  when it is useful and the source form remains available.
- For `research_status`, use `Verified`, `Probable`, `Possible`, `Disputed`,
  or `Rejected`, and explain the status in notes. A status is not a numeric
  probability.
- Use semicolons to separate multiple IDs in `source_ids`. Each ID must
  identify a row in the sources template when one is available.
- Do not store private document locations, private URLs, credentials, or
  unnecessary personal details in these files.
- The rows in `examples/` are invented test data, not family history or
  evidence. Never copy them into a real family tree as facts.

## Template fields

### `people.csv`

- `person_id`: stable person ID.
- `primary_name`, `given_names`, `surname`: recorded name forms.
- `name_variants`: other spellings or forms, separated by semicolons.
- `sex_or_recorded_gender`: only as stated by an identifiable source.
- `birth_date`, `death_date`: dates as known; see date conventions.
- `birth_date_precision`, `death_date_precision`: `day`, `month`, or `year`
  when applicable.
- `birth_place_id`, `death_place_id`: IDs from `locations.csv`.
- `notes`: concise, non-sensitive qualifications or context.
- `research_status`: status of the person record, with its reason in notes.
- `created_at`, `updated_at`: dates the project record was created or
  updated, in `YYYY-MM-DD` form.

### `relationships.csv`

- `relationship_id`: stable relationship ID.
- `person_1_id`, `person_2_id`: IDs from `people.csv`.
- `relationship_type`: e.g. `parent-child`, `spouse`, or `partner`; do not
  imply a biological relationship unless evidence supports it.
- `start_date`, `end_date`: complete dates when known; preserve partial or
  uncertain source wording in `notes`.
- `research_status`: status of the relationship, explained in `notes`.
- `notes`: relationship context, uncertainty, or limitations.

### `events.csv`

- `event_id`: stable event ID.
- `person_id`: ID from `people.csv`.
- `event_type`: e.g. birth, baptism, marriage, residence, migration, or death.
- `event_date`: date as supported by evidence.
- `date_precision`: `day`, `month`, or `year` when applicable.
- `location_id`: ID from `locations.csv`.
- `description`: concise event detail.
- `source_ids`: one or more IDs from `sources.csv`, separated by semicolons.
- `research_status`: status of this event, explained in `description` or
  notes recorded with the research.

### `locations.csv`

- `location_id`: stable location ID.
- `place_name`: name as written in the relevant source.
- `historical_name`, `modern_name`: historical and modern forms, when known.
- `country`, `region`: geographical context; distinguish historical from
  present-day jurisdictions in notes where needed.
- `latitude`, `longitude`: coordinates only when reliably identified.
- `valid_from`, `valid_to`: complete dates relevant to a historical name or
  boundary, when known.
- `notes`: name variants, boundary changes, or identification uncertainty.

### `sources.csv`

- `source_id`: stable source ID.
- `source_type`: e.g. civil record, parish register, census, photograph, or
  family recollection.
- `title_or_description`: identifying description without sensitive detail.
- `creator_or_archive`, `collection`, `reference_number`: source provenance.
- `record_date`: date of the record, if known.
- `repository_or_url`: public repository or public URL only.
- `access_date`: date accessed, in `YYYY-MM-DD` form.
- `original_file_reference`: non-sensitive source ID or safe label only, not
  a private file path.
- `page_or_image_reference`: page, image, or item locator, if applicable.
- `transcription_status`: e.g. `not started`, `in progress`, or `reviewed`.
- `reliability_notes`: what the source can and cannot establish.
