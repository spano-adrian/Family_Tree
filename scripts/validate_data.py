"""Read-only validation for the project's CSV dataset."""

import argparse
import re
import sys
from datetime import date
from pathlib import Path

if __package__:
    from .csv_io import read_csv
else:
    from csv_io import read_csv


ROOT = Path(__file__).resolve().parents[1]
TABLES = {
    "people": ("person_id", "P"),
    "relationships": ("relationship_id", "R"),
    "events": ("event_id", "E"),
    "locations": ("location_id", "L"),
    "sources": ("source_id", "S"),
}
RESEARCH_STATUSES = {"Verified", "Probable", "Possible", "Disputed", "Rejected"}
DATE_PRECISIONS = {"exact", "year", "month", "circa", "before", "after", "range"}
DATE_PATTERN = re.compile(r"^(\d{4})(?:-(\d{2})(?:-(\d{2}))?)?$")


def _date_parts(value: str) -> tuple[int, int, int] | None:
    match = DATE_PATTERN.fullmatch(value)
    if match is None:
        return None

    year, month, day = match.groups()
    year_number = int(year)
    if year_number < 1:
        return None
    if month is None:
        return year_number, 0, 0
    month_number = int(month)
    if day is None:
        if not 1 <= month_number <= 12:
            return None
        return year_number, month_number, 0
    try:
        date(year_number, month_number, int(day))
    except ValueError:
        return None
    return year_number, month_number, int(day)


def _valid_date(value: str, precision: str) -> bool:
    if precision == "range":
        parts = value.split("/")
        if len(parts) != 2:
            return False
        start, end = (_date_parts(part) for part in parts)
        return start is not None and end is not None and start <= end

    parsed = _date_parts(value)
    if parsed is None:
        return False
    if precision == "exact":
        return bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", value))
    if precision == "year":
        return bool(re.fullmatch(r"\d{4}", value))
    if precision == "month":
        return bool(re.fullmatch(r"\d{4}-\d{2}", value))
    return True


def is_valid_date(value: str, precision: str) -> bool:
    """Return whether a date value matches the project's precision rules."""
    return precision in DATE_PRECISIONS and _valid_date(value, precision)


def _validate_date(
    errors: list[str],
    table: str,
    row_number: int,
    row: dict[str, str],
    value_field: str,
    precision_field: str,
) -> None:
    value = row.get(value_field, "")
    precision = row.get(precision_field, "")
    location = f"{table}.csv row {row_number}"

    if not value and precision:
        errors.append(f"{location}: {precision_field} is set but {value_field} is blank")
    elif value and not precision:
        errors.append(f"{location}: {value_field} requires {precision_field}")
    elif precision and precision not in DATE_PRECISIONS:
        errors.append(f"{location}: unsupported {precision_field} {precision!r}")
    elif value and precision and not is_valid_date(value, precision):
        errors.append(
            f"{location}: {value_field} {value!r} is invalid for precision {precision!r}"
        )


def validate_dataset(data_dir: Path, templates_dir: Path) -> list[str]:
    errors: list[str] = []
    rows_by_table: dict[str, list[dict[str, str]]] = {}
    ids_by_table: dict[str, set[str]] = {}

    for table, (id_field, prefix) in TABLES.items():
        filename = f"{table}.csv"
        try:
            expected_fields, _ = read_csv(templates_dir / filename)
            fields, rows = read_csv(data_dir / filename)
        except (OSError, ValueError) as exc:
            errors.append(str(exc))
            continue

        if fields != expected_fields:
            errors.append(
                f"{filename}: columns do not match data/templates/{filename}"
            )
            continue

        rows_by_table[table] = rows
        seen: set[str] = set()
        ids_by_table[table] = seen
        expected_id = re.compile(rf"^{prefix}\d{{6}}$")

        for row_number, row in enumerate(rows, start=2):
            record_id = row[id_field]
            location = f"{filename} row {row_number}"
            if not record_id:
                errors.append(f"{location}: {id_field} is blank")
            elif not expected_id.fullmatch(record_id):
                errors.append(
                    f"{location}: invalid {id_field} {record_id!r}; "
                    f"expected {prefix} followed by six digits"
                )
            if record_id and record_id in seen:
                errors.append(f"{location}: duplicate {id_field} {record_id!r}")
            seen.add(record_id)

            if table in {"people", "relationships", "events"}:
                status = row["research_status"]
                if not status:
                    errors.append(f"{location}: research_status is blank")
                elif status not in RESEARCH_STATUSES:
                    errors.append(
                        f"{location}: unsupported research_status {status!r}"
                    )

            if table == "people":
                _validate_date(
                    errors, table, row_number, row, "birth_date", "birth_date_precision"
                )
                _validate_date(
                    errors, table, row_number, row, "death_date", "death_date_precision"
                )
            elif table == "events":
                _validate_date(
                    errors, table, row_number, row, "event_date", "date_precision"
                )

    def check_reference(
        table: str,
        row_number: int,
        row: dict[str, str],
        field: str,
        target_table: str,
        *,
        required: bool = False,
    ) -> None:
        value = row[field]
        location = f"{table}.csv row {row_number}"
        if not value:
            if required:
                errors.append(f"{location}: {field} is blank")
            return
        if value not in ids_by_table.get(target_table, set()):
            errors.append(
                f"{location}: {field} references unknown {target_table} ID {value!r}"
            )

    for row_number, row in enumerate(rows_by_table.get("people", []), start=2):
        for field in ("birth_place_id", "death_place_id"):
            check_reference("people", row_number, row, field, "locations")

    for row_number, row in enumerate(rows_by_table.get("relationships", []), start=2):
        check_reference(
            "relationships", row_number, row, "person_1_id", "people", required=True
        )
        check_reference(
            "relationships", row_number, row, "person_2_id", "people", required=True
        )
        if row["person_1_id"] and row["person_1_id"] == row["person_2_id"]:
            errors.append(
                f"relationships.csv row {row_number}: a person cannot be related to themselves"
            )
        _check_source_ids(errors, "relationships", row_number, row, ids_by_table)

    for row_number, row in enumerate(rows_by_table.get("events", []), start=2):
        check_reference("events", row_number, row, "person_id", "people", required=True)
        check_reference("events", row_number, row, "location_id", "locations")
        _check_source_ids(errors, "events", row_number, row, ids_by_table)

    return errors


def _check_source_ids(
    errors: list[str],
    table: str,
    row_number: int,
    row: dict[str, str],
    ids_by_table: dict[str, set[str]],
) -> None:
    raw_ids = row["source_ids"]
    if not raw_ids:
        return

    for source_id in raw_ids.split(";"):
        location = f"{table}.csv row {row_number}"
        if not source_id or source_id != source_id.strip():
            errors.append(f"{location}: source_ids contains an empty or padded ID")
            continue
        if source_id not in ids_by_table.get("sources", set()):
            errors.append(
                f"{location}: source_ids references unknown sources ID {source_id!r}"
            )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=ROOT / "data" / "examples")
    parser.add_argument("--templates-dir", type=Path, default=ROOT / "data" / "templates")
    args = parser.parse_args()

    errors = validate_dataset(args.data_dir, args.templates_dir)
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        print(f"Validation failed with {len(errors)} error(s).", file=sys.stderr)
        return 1

    print(f"Validated CSV data in {args.data_dir}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
