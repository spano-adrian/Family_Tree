"""Small CSV helpers for the project's portable data files."""

import csv
from pathlib import Path
from typing import Iterable, Mapping


def read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    path = Path(path)
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames is None:
            raise ValueError(f"{path}: missing CSV header")
        fieldnames = reader.fieldnames
        if len(fieldnames) != len(set(fieldnames)):
            raise ValueError(f"{path}: duplicate column names")

        rows = []
        for row_number, row in enumerate(reader, start=2):
            if None in row:
                raise ValueError(f"{path}: row {row_number} has extra columns")
            if any(value is None for value in row.values()):
                raise ValueError(f"{path}: row {row_number} has missing columns")
            rows.append(dict(row))

    return fieldnames, rows


def write_csv(
    path: Path,
    fieldnames: list[str],
    rows: Iterable[Mapping[str, str]],
    *,
    overwrite: bool = False,
) -> None:
    if not fieldnames:
        raise ValueError("CSV output requires at least one column")
    if len(fieldnames) != len(set(fieldnames)):
        raise ValueError("CSV output column names must be unique")

    path = Path(path)
    mode = "w" if overwrite else "x"
    with path.open(mode, encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames, extrasaction="raise")
        writer.writeheader()
        writer.writerows(rows)
