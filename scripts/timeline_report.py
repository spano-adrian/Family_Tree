"""Create a read-only CSV timeline from the dataset's recorded events."""

import argparse
import csv
import sys
from pathlib import Path
from typing import TextIO

if __package__:
    from .csv_io import read_csv, write_csv
    from .validate_data import validate_dataset
else:
    from csv_io import read_csv, write_csv
    from validate_data import validate_dataset


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_FIELDS = [
    "event_id",
    "event_date",
    "date_precision",
    "event_type",
    "person_id",
    "person_name",
    "location_id",
    "place_name",
    "source_ids",
    "research_status",
    "description",
]


def _date_sort_key(value: str, event_id: str) -> tuple[int, int, int, int, str]:
    if not value:
        return 1, 0, 0, 0, event_id

    start = value.split("/", 1)[0]
    parts = start.split("-")
    try:
        year = int(parts[0])
        month = int(parts[1]) if len(parts) > 1 else 0
        day = int(parts[2]) if len(parts) > 2 else 0
    except ValueError:
        return 1, 0, 0, 0, event_id
    return 0, year, month, day, event_id


def timeline_rows(data_dir: Path, templates_dir: Path) -> list[dict[str, str]]:
    errors = validate_dataset(data_dir, templates_dir)
    if errors:
        raise ValueError("Dataset validation failed:\n" + "\n".join(errors))

    _, people = read_csv(data_dir / "people.csv")
    _, locations = read_csv(data_dir / "locations.csv")
    _, events = read_csv(data_dir / "events.csv")
    people_by_id = {row["person_id"]: row for row in people}
    locations_by_id = {row["location_id"]: row for row in locations}

    rows = []
    for event in events:
        person = people_by_id[event["person_id"]]
        location = locations_by_id.get(event["location_id"], {})
        rows.append(
            {
                "event_id": event["event_id"],
                "event_date": event["event_date"],
                "date_precision": event["date_precision"],
                "event_type": event["event_type"],
                "person_id": event["person_id"],
                "person_name": person["primary_name"],
                "location_id": event["location_id"],
                "place_name": location.get("place_name", ""),
                "source_ids": event["source_ids"],
                "research_status": event["research_status"],
                "description": event["description"],
            }
        )

    return sorted(
        rows,
        key=lambda row: _date_sort_key(row["event_date"], row["event_id"]),
    )


def write_report(stream: TextIO, rows: list[dict[str, str]]) -> None:
    writer = csv.DictWriter(stream, fieldnames=OUTPUT_FIELDS)
    writer.writeheader()
    writer.writerows(rows)


def _ensure_output_is_not_input(
    output: Path, data_dir: Path, templates_dir: Path
) -> None:
    target = output.resolve()
    protected_paths = {
        (directory / f"{table}.csv").resolve()
        for directory in (data_dir, templates_dir)
        for table in ("people", "relationships", "events", "locations", "sources")
    }
    if target in protected_paths:
        raise ValueError("Timeline output cannot replace a data or template CSV")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=ROOT / "data" / "examples")
    parser.add_argument("--templates-dir", type=Path, default=ROOT / "data" / "templates")
    parser.add_argument("--output", type=Path, help="write to a new CSV file instead of stdout")
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="allow replacing the specified output file",
    )
    args = parser.parse_args()

    if args.overwrite and args.output is None:
        parser.error("--overwrite requires --output")

    try:
        if args.output:
            _ensure_output_is_not_input(args.output, args.data_dir, args.templates_dir)
        rows = timeline_rows(args.data_dir, args.templates_dir)
        if args.output:
            write_csv(args.output, OUTPUT_FIELDS, rows, overwrite=args.overwrite)
            print(f"Wrote {len(rows)} event(s) to {args.output}.")
        else:
            write_report(sys.stdout, rows)
    except (OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
