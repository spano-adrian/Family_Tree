"""Load family photos, portraits and stories from a private media folder.

The folder stays outside the repository and its files are never changed. Small
copies without camera metadata are embedded in the generated atlas.
"""

import base64
import csv
import io
import re
from pathlib import Path

if __package__:
    from .validate_data import is_valid_date
else:
    from validate_data import is_valid_date


PHOTO_SIZE = 1400
PORTRAIT_SIZE = 192
PHOTO_COLUMNS = ("file", "people", "caption", "date", "place")
PORTRAIT_COLUMNS = ("person", "file", "x", "y", "size")


def _read_table(path: Path, columns: tuple[str, ...]) -> list[dict[str, str]]:
    if not path.is_file():
        return []
    text = path.read_text(encoding="utf-8-sig")
    # Some spreadsheet programs save CSV files with semicolons.
    delimiter = ";" if ";" in text.split("\n", 1)[0] else ","
    reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)
    if tuple(reader.fieldnames or ()) != columns:
        raise ValueError(f"{path.name} must have the columns: {', '.join(columns)}.")
    return [{key: (row[key] or "").strip() for key in columns} for row in reader if any(row.values())]


def _media_file(folder: Path, name: str) -> Path:
    path = (folder / name).resolve()
    if not path.is_relative_to(folder.resolve()):
        raise ValueError(f"The photo must be inside the media folder: {name}")
    if not path.is_file():
        raise ValueError(f"The photo does not exist: {name}")
    return path


def _photo_date(value: str, name: str) -> tuple[str | None, str | None]:
    if not value:
        return None, None
    circa = re.fullmatch(r"(?:c\.?|circa|about)\s*(\d{4})", value, re.IGNORECASE)
    if circa:
        return circa[1], "circa"
    precision = {4: "year", 7: "month", 10: "exact"}.get(len(value), "")
    if not is_valid_date(value, precision):
        raise ValueError(f"{name}: write the date as 2018, 2018-12, 2018-12-18 or c. 2018.")
    return value, precision


def _data_uri(image, quality: int) -> str:
    # A fresh image drops location and other camera metadata.
    buffer = io.BytesIO()
    image.save(buffer, "JPEG", quality=quality, optimize=True, progressive=True)
    return "data:image/jpeg;base64," + base64.b64encode(buffer.getvalue()).decode("ascii")


def _open_image(path: Path):
    try:
        from PIL import Image, ImageOps
    except ImportError as exc:
        raise ValueError(
            "Photos need the Pillow package: python -m pip install Pillow. "
            "Use --no-media to build the atlas without photos."
        ) from exc
    with Image.open(path) as image:
        upright = ImageOps.exif_transpose(image).convert("RGB")
    clean = Image.new("RGB", upright.size)
    clean.paste(upright)
    return clean


def _stories(folder: Path, person_ids: set[str]) -> dict[str, list[dict[str, str]]]:
    stories: dict[str, list[dict[str, str]]] = {}
    for path in sorted(folder.rglob("*.md")):
        header, _, body = path.read_text(encoding="utf-8-sig").replace("\r\n", "\n").partition("\n\n")
        fields = dict(re.findall(r"^(Person|Title):[ \t]*(.*?)[ \t]*$", header, re.MULTILINE))
        person_id = fields.get("Person")
        if not person_id or not body.strip():
            continue
        if person_id not in person_ids:
            raise ValueError(f"{path.name}: {person_id} is not a person in the database.")
        stories.setdefault(person_id, []).append({"title": fields.get("Title", ""), "text": body.strip()})
    return stories


def load_media(
    folder: Path, person_ids: set[str], place_ids: dict[str, str]
) -> dict[str, object]:
    """Return embedded photos, portraits by person and stories by person."""
    folder = Path(folder)
    if not folder.is_dir():
        raise ValueError(f"The media folder does not exist: {folder}")
    photos = []
    for number, row in enumerate(_read_table(folder / "photos.csv", PHOTO_COLUMNS), start=1):
        name = row["file"]
        people = row["people"].split()
        unknown = [person for person in people if person not in person_ids]
        if unknown or not people:
            raise ValueError(f"{name}: list known person IDs in the people column, not {row['people']!r}.")
        date, precision = _photo_date(row["date"], name)
        image = _open_image(_media_file(folder, name))
        image.thumbnail((PHOTO_SIZE, PHOTO_SIZE))
        photos.append({
            "id": f"photo-{number}", "src": _data_uri(image, 80),
            "width": image.width, "height": image.height, "people": people,
            "caption": row["caption"], "date": date, "datePrecision": precision,
            "place": row["place"] or None, "placeId": place_ids.get(row["place"]),
        })
    portraits = {}
    for row in _read_table(folder / "portraits.csv", PORTRAIT_COLUMNS):
        if row["person"] not in person_ids:
            raise ValueError(f"portraits.csv: {row['person']} is not a person in the database.")
        image = _open_image(_media_file(folder, row["file"]))
        try:
            x, y, size = (float(row[key]) / 100 for key in ("x", "y", "size"))
        except ValueError as exc:
            raise ValueError(f"portraits.csv: x, y and size for {row['person']} must be percentages.") from exc
        half = size * image.width / 2
        if half < 1:
            raise ValueError(f"portraits.csv: the size for {row['person']} must be above zero.")
        centre = x * image.width, y * image.height
        crop = image.crop((round(centre[0] - half), round(centre[1] - half),
                           round(centre[0] + half), round(centre[1] + half)))
        portraits[row["person"]] = _data_uri(crop.resize((PORTRAIT_SIZE, PORTRAIT_SIZE)), 85)
    return {"photos": photos, "portraits": portraits, "stories": _stories(folder, person_ids)}
