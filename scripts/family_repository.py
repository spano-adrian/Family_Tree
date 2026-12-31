"""Validated read/write operations for the local family-history database."""

import sqlite3
from datetime import datetime, timezone

if __package__:
    from .validate_data import is_valid_date
else:
    from validate_data import is_valid_date


RECORD_FIELDS = {
    "people": (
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
    ),
    "relationships": (
        "person_1_id",
        "person_2_id",
        "relationship_type",
        "start_date",
        "end_date",
        "research_status",
        "notes",
    ),
    "events": (
        "person_id",
        "event_type",
        "event_date",
        "date_precision",
        "location_id",
        "description",
        "research_status",
    ),
    "locations": (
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
    ),
    "sources": (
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
    ),
}

RECORD_IDS = {
    "people": ("person_id", "P"),
    "relationships": ("relationship_id", "R"),
    "events": ("event_id", "E"),
    "locations": ("location_id", "L"),
    "sources": ("source_id", "S"),
}

REQUIRED_FIELDS = {
    "people": ("primary_name", "research_status"),
    "relationships": (
        "person_1_id",
        "person_2_id",
        "relationship_type",
        "research_status",
    ),
    "events": ("person_id", "event_type", "research_status"),
    "locations": ("place_name",),
    "sources": ("source_type", "title_or_description"),
}

CITATION_TABLES = {
    "person": ("person_sources", "person_id", "people"),
    "event": ("event_sources", "event_id", "events"),
    "relationship": ("relationship_sources", "relationship_id", "relationships"),
}

RESEARCH_STATUSES = ("Verified", "Probable", "Possible", "Disputed", "Rejected")
DATE_PRECISIONS = ("exact", "year", "month", "circa", "before", "after", "range")


def _table_config(table: str) -> tuple[str, str]:
    try:
        return RECORD_IDS[table]
    except KeyError as exc:
        raise ValueError(f"Unsupported record type {table!r}.") from exc


def _select_dicts(
    connection: sqlite3.Connection,
    sql: str,
    parameters: tuple[object, ...] = (),
) -> list[dict[str, object]]:
    cursor = connection.execute(sql, parameters)
    columns = [column[0] for column in cursor.description or ()]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]


def list_records(
    connection: sqlite3.Connection,
    table: str,
) -> list[dict[str, object]]:
    id_field, _ = _table_config(table)
    return _select_dicts(
        connection,
        f"SELECT * FROM {table} ORDER BY {id_field}",
    )


def get_record(
    connection: sqlite3.Connection,
    table: str,
    record_id: str,
) -> dict[str, object] | None:
    id_field, _ = _table_config(table)
    rows = _select_dicts(
        connection,
        f"SELECT * FROM {table} WHERE {id_field} = ?",
        (record_id,),
    )
    return rows[0] if rows else None


def _clean_fields(table: str, fields: dict[str, object]) -> dict[str, object]:
    allowed = set(RECORD_FIELDS[table])
    unknown = set(fields) - allowed
    if unknown:
        raise ValueError(f"Unsupported fields for {table}: {', '.join(sorted(unknown))}")

    cleaned = {}
    for field, value in fields.items():
        if isinstance(value, str):
            value = value.strip() or None
        cleaned[field] = value

    missing = [
        field
        for field in REQUIRED_FIELDS[table]
        if not cleaned.get(field)
    ]
    if missing:
        raise ValueError(f"Required field(s) missing: {', '.join(missing)}.")

    if table in {"people", "events"}:
        date_pairs = (
            (
                ("birth_date", "birth_date_precision"),
                ("death_date", "death_date_precision"),
            )
            if table == "people"
            else (("event_date", "date_precision"),)
        )
        for date_field, precision_field in date_pairs:
            value = cleaned.get(date_field)
            precision = cleaned.get(precision_field)
            if value is None and precision is None:
                continue
            if value is None or precision is None:
                raise ValueError(
                    f"{date_field} and {precision_field} must be supplied together."
                )
            if precision not in DATE_PRECISIONS or not is_valid_date(value, precision):
                raise ValueError(
                    f"{date_field} {value!r} is invalid for precision {precision!r}."
                )

    if table == "locations":
        for field, lower, upper in (
            ("latitude", -90.0, 90.0),
            ("longitude", -180.0, 180.0),
        ):
            value = cleaned.get(field)
            if value is None:
                continue
            try:
                number = float(value)
            except (TypeError, ValueError) as exc:
                raise ValueError(f"{field} must be a number.") from exc
            if not lower <= number <= upper:
                raise ValueError(f"{field} must be between {lower} and {upper}.")
            cleaned[field] = number

    if "research_status" in cleaned and cleaned["research_status"] not in RESEARCH_STATUSES:
        raise ValueError("Choose a supported research status.")
    return cleaned


def _next_id(connection: sqlite3.Connection, table: str) -> str:
    id_field, prefix = _table_config(table)
    highest_id = connection.execute(
        f"SELECT MAX({id_field}) FROM {table}"
    ).fetchone()[0]
    next_number = int(highest_id[1:]) + 1 if highest_id else 1
    if next_number > 999999:
        raise ValueError(f"No more IDs are available for {table}.")
    return f"{prefix}{next_number:06d}"


def create_record(
    connection: sqlite3.Connection,
    table: str,
    fields: dict[str, object],
) -> str:
    _table_config(table)
    cleaned = _clean_fields(table, fields)
    for field in RECORD_FIELDS[table]:
        cleaned.setdefault(field, None)

    with connection:
        connection.execute("BEGIN IMMEDIATE")
        record_id = _next_id(connection, table)
        id_field, _ = RECORD_IDS[table]
        if table == "people":
            now = datetime.now(timezone.utc).isoformat(timespec="seconds")
            cleaned["created_at"] = now
            cleaned["updated_at"] = now
        columns = (id_field,) + RECORD_FIELDS[table]
        values = (record_id,) + tuple(cleaned[field] for field in RECORD_FIELDS[table])
        if table == "people":
            columns += ("created_at", "updated_at")
            values += (cleaned["created_at"], cleaned["updated_at"])
        placeholders = ", ".join("?" for _ in columns)
        column_sql = ", ".join(columns)
        connection.execute(
            f"INSERT INTO {table} ({column_sql}) VALUES ({placeholders})",
            values,
        )
    return record_id


def update_record(
    connection: sqlite3.Connection,
    table: str,
    record_id: str,
    fields: dict[str, object],
) -> None:
    id_field, _ = _table_config(table)
    current = get_record(connection, table, record_id)
    if current is None:
        raise ValueError(f"Record {record_id!r} does not exist.")

    merged = {
        field: current.get(field)
        for field in RECORD_FIELDS[table]
    }
    merged.update(fields)
    cleaned = _clean_fields(table, merged)
    updates = dict(cleaned)
    if table == "people":
        updates["updated_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    assignments = ", ".join(f"{field} = ?" for field in updates)
    values = tuple(updates.values()) + (record_id,)
    with connection:
        connection.execute(
            f"UPDATE {table} SET {assignments} WHERE {id_field} = ?",
            values,
        )


def list_citations(connection: sqlite3.Connection) -> list[dict[str, object]]:
    return _select_dicts(
        connection,
        """
        SELECT 'person' AS record_type, person_id AS record_id,
               source_id, locator, notes
        FROM person_sources
        UNION ALL
        SELECT 'event', event_id, source_id, locator, notes
        FROM event_sources
        UNION ALL
        SELECT 'relationship', relationship_id, source_id, locator, notes
        FROM relationship_sources
        ORDER BY record_type, record_id, source_id, locator
        """,
    )


def add_citation(
    connection: sqlite3.Connection,
    record_type: str,
    record_id: str,
    source_id: str,
    locator: str = "",
    notes: str | None = None,
) -> None:
    try:
        table, owner_field, _ = CITATION_TABLES[record_type]
    except KeyError as exc:
        raise ValueError(f"Unsupported citation target {record_type!r}.") from exc
    with connection:
        connection.execute(
            f"INSERT INTO {table} ({owner_field}, source_id, locator, notes) "
            "VALUES (?, ?, ?, ?)",
            (record_id, source_id, locator.strip(), (notes or "").strip() or None),
        )


def update_citation(
    connection: sqlite3.Connection,
    record_type: str,
    record_id: str,
    source_id: str,
    old_locator: str,
    locator: str,
    notes: str | None = None,
) -> None:
    try:
        table, owner_field, _ = CITATION_TABLES[record_type]
    except KeyError as exc:
        raise ValueError(f"Unsupported citation target {record_type!r}.") from exc
    with connection:
        cursor = connection.execute(
            f"UPDATE {table} SET locator = ?, notes = ? "
            f"WHERE {owner_field} = ? AND source_id = ? AND locator = ?",
            (
                locator.strip(),
                (notes or "").strip() or None,
                record_id,
                source_id,
                old_locator,
            ),
        )
        if cursor.rowcount != 1:
            raise ValueError("The selected source link no longer exists.")
