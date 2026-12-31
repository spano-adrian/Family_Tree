"""Initialize the local SQLite store and import a validated CSV dataset."""

import argparse
import os
import sqlite3
import sys
from pathlib import Path

if __package__:
    from .csv_io import read_csv
    from .validate_data import validate_dataset
else:
    from csv_io import read_csv
    from validate_data import validate_dataset


ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "data" / "family_origins.sql"
SCHEMA_VERSION = 1
TABLES = ("people", "relationships", "events", "locations", "sources")
DATA_TABLES = TABLES + ("person_sources", "event_sources", "relationship_sources")


def default_database_path() -> Path:
    if os.name == "nt":
        local_data = os.environ.get("LOCALAPPDATA")
        data_root = (
            Path(local_data)
            if local_data
            else Path.home() / "AppData" / "Local"
        )
    elif sys.platform == "darwin":
        data_root = Path.home() / "Library" / "Application Support"
    else:
        xdg_data = os.environ.get("XDG_DATA_HOME")
        data_root = Path(xdg_data) if xdg_data else Path.home() / ".local" / "share"
    return data_root / "FamilyOrigins" / "family-origins.sqlite3"


def _resolved_database_path(database_path: Path) -> Path:
    path = Path(database_path).expanduser().resolve()
    try:
        path.relative_to(ROOT)
    except ValueError:
        return path
    raise ValueError("The SQLite database must be stored outside the Git repository.")


def connect_database(database_path: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(_resolved_database_path(database_path))
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def connect_readonly_database(database_path: Path) -> sqlite3.Connection:
    """Open an existing database without allowing writes."""
    path = _resolved_database_path(database_path)
    if not path.is_file():
        raise FileNotFoundError(f"Database does not exist: {path}")
    connection = sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True)
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA query_only = ON")
    return connection


def initialize_database(database_path: Path) -> bool:
    """Create schema version 1, or validate an existing version 1 database."""
    path = _resolved_database_path(database_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    try:
        connection.execute("PRAGMA foreign_keys = ON")
        table_names = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master "
                "WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
            )
        }
        if table_names:
            required_tables = {
                "schema_version",
                "people",
                "relationships",
                "events",
                "locations",
                "sources",
                "person_sources",
                "event_sources",
                "relationship_sources",
            }
            if not required_tables.issubset(table_names):
                raise ValueError(
                    "The existing database has an unknown or incomplete schema; "
                    "it was not changed."
                )
            row = connection.execute(
                "SELECT version FROM schema_version WHERE singleton = 1"
            ).fetchone()
            if row is None or row[0] != SCHEMA_VERSION:
                found = "missing" if row is None else str(row[0])
                raise ValueError(
                    f"Database schema version {found} is not supported; "
                    f"expected {SCHEMA_VERSION}. The database was not changed."
                )
            return False

        connection.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        row = connection.execute(
            "SELECT version FROM schema_version WHERE singleton = 1"
        ).fetchone()
        if row is None or row[0] != SCHEMA_VERSION:
            raise RuntimeError("The database schema did not initialize correctly.")
        return True
    finally:
        connection.close()


def _nullable_text(row: dict[str, str], field: str) -> str | None:
    return row[field] or None


def _row_values(
    row: dict[str, str],
    fields: tuple[str, ...],
) -> tuple[str | None, ...]:
    return tuple(_nullable_text(row, field) for field in fields)


def _source_ids(raw_ids: str) -> list[str]:
    return raw_ids.split(";") if raw_ids else []


def _source_locator(row: dict[str, str]) -> str:
    return ", ".join(
        value
        for value in (row["reference_number"], row["page_or_image_reference"])
        if value
    )


def _ensure_empty_database(connection: sqlite3.Connection) -> None:
    for table in DATA_TABLES:
        count = connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        if count:
            raise ValueError(
                "CSV import is supported only into an empty database; "
                f"table {table!r} already contains data."
            )


def import_csv_dataset(
    database_path: Path,
    data_dir: Path,
    templates_dir: Path,
) -> dict[str, int]:
    """Import one validated dataset into an empty database in a transaction."""
    errors = validate_dataset(data_dir, templates_dir)
    if errors:
        raise ValueError("CSV validation failed:\n" + "\n".join(errors))

    rows = {
        table: read_csv(Path(data_dir) / f"{table}.csv")[1]
        for table in TABLES
    }
    source_locators = {
        row["source_id"]: _source_locator(row)
        for row in rows["sources"]
    }
    initialize_database(database_path)
    connection = connect_database(_resolved_database_path(database_path))
    try:
        with connection:
            connection.execute("BEGIN IMMEDIATE")
            _ensure_empty_database(connection)

            location_fields = (
                "location_id",
                "place_name",
                "historical_name",
                "modern_name",
                "country",
                "region",
                "latitude",
                "longitude",
                "valid_from",
                "valid_to",
                "notes",
            )
            for row in rows["locations"]:
                values = list(_row_values(row, location_fields))
                for index in (6, 7):
                    if values[index] is not None:
                        values[index] = float(values[index])
                connection.execute(
                    "INSERT INTO locations VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    values,
                )

            source_fields = (
                "source_id",
                "source_type",
                "title_or_description",
                "creator_or_archive",
                "collection",
                "reference_number",
                "record_date",
                "repository_or_url",
                "access_date",
                "original_file_reference",
                "page_or_image_reference",
                "transcription_status",
                "reliability_notes",
            )
            connection.executemany(
                "INSERT INTO sources VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                [_row_values(row, source_fields) for row in rows["sources"]],
            )

            person_fields = (
                "person_id",
                "primary_name",
                "given_names",
                "surname",
                "name_variants",
                "sex_or_recorded_gender",
                "birth_date",
                "birth_date_precision",
                "birth_place_id",
                "death_date",
                "death_date_precision",
                "death_place_id",
                "notes",
                "research_status",
                "created_at",
                "updated_at",
            )
            connection.executemany(
                "INSERT INTO people VALUES "
                "(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                [_row_values(row, person_fields) for row in rows["people"]],
            )

            for row in rows["events"]:
                connection.execute(
                    "INSERT INTO events VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    _row_values(
                        row,
                        (
                            "event_id",
                            "person_id",
                            "event_type",
                            "event_date",
                            "date_precision",
                            "location_id",
                            "description",
                            "research_status",
                        ),
                    ),
                )
                connection.executemany(
                    "INSERT INTO event_sources (event_id, source_id, locator) "
                    "VALUES (?, ?, ?)",
                    [
                        (
                            row["event_id"],
                            source_id,
                            source_locators[source_id],
                        )
                        for source_id in _source_ids(row["source_ids"])
                    ],
                )

            for row in rows["relationships"]:
                connection.execute(
                    "INSERT INTO relationships VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    _row_values(
                        row,
                        (
                            "relationship_id",
                            "person_1_id",
                            "person_2_id",
                            "relationship_type",
                            "start_date",
                            "end_date",
                            "research_status",
                            "notes",
                        ),
                    ),
                )
                connection.executemany(
                    "INSERT INTO relationship_sources "
                    "(relationship_id, source_id, locator) VALUES (?, ?, ?)",
                    [
                        (
                            row["relationship_id"],
                            source_id,
                            source_locators[source_id],
                        )
                        for source_id in _source_ids(row["source_ids"])
                    ],
                )
        return {
            table: len(rows[table])
            for table in TABLES
        }
    finally:
        connection.close()


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="initialize the local database")
    init_parser.add_argument("--db-path", type=Path, default=default_database_path())

    import_parser = subparsers.add_parser(
        "import-csv", help="import a validated CSV dataset into an empty database"
    )
    import_parser.add_argument("--db-path", type=Path, required=True)
    import_parser.add_argument("--data-dir", type=Path, required=True)
    import_parser.add_argument(
        "--templates-dir", type=Path, default=ROOT / "data" / "templates"
    )
    return parser


def main() -> int:
    parser = _parser()
    args = parser.parse_args()
    try:
        if args.command == "init":
            created = initialize_database(args.db_path)
            state = "Initialized" if created else "Already initialized"
            print(f"{state} SQLite database at {args.db_path.expanduser().resolve()}")
            return 0

        counts = import_csv_dataset(args.db_path, args.data_dir, args.templates_dir)
        summary = ", ".join(f"{table}={count}" for table, count in counts.items())
        print(f"Imported validated CSV dataset ({summary}).")
        print(f"Database: {_resolved_database_path(args.db_path)}")
        return 0
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
