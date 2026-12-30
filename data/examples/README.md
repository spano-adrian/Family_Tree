# Fictional test dataset

Every name, place, date, and source in these files is invented for software
testing. They do not describe real people, a real place, or historical
evidence. The dataset demonstrates that stable IDs—not names—identify
records.

## Missing and uncertain values

- A blank means unknown or not recorded in this example; it does not mean
  that the event did not happen. For example, `P000002` has no recorded
  birth date or place. The dataset does not use literal values such as
  `unknown` or `N/A` in structured fields.
- `P000001` and event `E000001` use `1880` with precision `year`. This is a
  year-only date, not an exact date.
- Relationship `R000001` is `Possible`, not confirmed. It is an open
  question supplied by the test fixture, not a conclusion inferred from the
  household source. `S000002` records co-residence only and is not evidence
  of kinship. The hypothesis exists only to exercise uncertainty fields.
- `Possible` is a research status, not a numerical probability. The reason
  and the source IDs, including their limitations, are recorded in the
  relevant notes or event description.

## Gramps transfer check

Gramps is not installed in the environment where this dataset was prepared,
so an application import or transfer has **not** been run or verified. Do
not treat this guide as evidence that Gramps accepted the data.

When Gramps is available, use a separate temporary family tree for this
check:

1. Create the two people from `people.csv`; retain their `person_id` values
   in a note or custom reference field, since Gramps assigns its own internal
   IDs.
2. Leave `P000002`'s unknown birth fields empty. Enter `P000001`'s birth as
   the year 1880, not as an invented month or day.
3. Create the fictional `Sampleton` place, then add the birth and residence
   events from `events.csv` and attach their corresponding sources from
   `sources.csv`.
4. Keep `R000001` as a note or research hypothesis. Do not create a
   parent-child family link from it: the cited synthetic source does not
   establish that relationship.
5. Check that the people, year-only date, blank values, place, events,
   sources, and uncertainty note are represented as intended. Discard the
   temporary tree after the test.
