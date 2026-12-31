"""Preview and apply changes from a new FamilySearch GEDCOM export.

The new export is compared with the previous one, so only changes made on
FamilySearch are proposed. Corrections made in the local database are kept.
"""

import argparse
import re
import shutil
import sqlite3
import sys
import tempfile
import unicodedata
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

if __package__:
    from .family_db import connect_database, default_database_path, initialize_database
    from .family_repository import add_citation, create_record, get_record, list_records, update_record
    from .family_web import DECEASED_NOTE
    from .validate_data import is_valid_date
else:
    from family_db import connect_database, default_database_path, initialize_database
    from family_repository import add_citation, create_record, get_record, list_records, update_record
    from family_web import DECEASED_NOTE
    from validate_data import is_valid_date


BASELINE_NAME = "familysearch-last-import.ged"
ID_PREFIX = "FamilySearch ID "
MONTHS = {name: index for index, name in enumerate(
    "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split(), start=1
)}
VITALS = {"BIRT": "birth", "DEAT": "death"}
SINGLE_EVENTS = {"CHR": "christening", "BAPM": "baptism", "BURI": "burial", "CREM": "cremation"}
OTHER_EVENTS = {
    "RESI": "residence", "OCCU": "occupation", "NATU": "naturalization", "IMMI": "immigration",
    "EMIG": "emigration", "CENS": "census", "EDUC": "education", "GRAD": "graduation",
}
IGNORED_TAGS = {"NAME", "SEX", "FAMS", "FAMC", "CHAN", "REFN", "RIN", "_UID", "_FSFTID"}


@dataclass(frozen=True)
class Fact:
    date: tuple[str, str] | None = None
    place: str | None = None
    value: str | None = None


@dataclass
class Person:
    familysearch_id: str
    name: str
    given: str | None
    surname: str | None
    sex: str | None
    facts: dict[str, list[Fact]] = field(default_factory=dict)
    other_tags: set[str] = field(default_factory=set)

    def first(self, tag: str) -> Fact:
        return self.facts.get(tag, [Fact()])[0]


@dataclass
class Tree:
    people: dict[str, Person] = field(default_factory=dict)
    parent_links: set[tuple[str, str]] = field(default_factory=set)
    couples: dict[tuple[str, str], Fact] = field(default_factory=dict)
    problems: list[str] = field(default_factory=list)


@dataclass
class Report:
    changes: list[str] = field(default_factory=list)
    conflicts: list[str] = field(default_factory=list)
    questions: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def text(self) -> str:
        parts = []
        for title, lines in (
            ("Changes", self.changes),
            ("Kept your version (FamilySearch now says something different)", self.conflicts),
            ("Needs your decision before anything can be applied", self.questions),
            ("For information, no action taken", self.notes),
        ):
            if lines:
                parts.append(f"{title} ({len(lines)})\n" + "\n".join(f"  - {line}" for line in lines))
        return "\n\n".join(parts) or "Nothing has changed since the last import."


def _clean(value: str | None) -> str | None:
    return " ".join((value or "").split()) or None


def _name_key(value: str | None) -> str:
    plain = unicodedata.normalize("NFD", _clean(value) or "")
    return "".join(letter for letter in plain if not unicodedata.combining(letter)).casefold()


def _simple_date(text: str) -> tuple[str, str] | None:
    match = re.fullmatch(r"(?:(?:(\d{1,2}) )?([A-Z]{3}) )?(\d{4})", text)
    if not match or (match[2] and match[2] not in MONTHS):
        return None
    day, month, year = match.groups()
    if day:
        return f"{year}-{MONTHS[month]:02d}-{int(day):02d}", "exact"
    return (f"{year}-{MONTHS[month]:02d}", "month") if month else (year, "year")


def parse_date(text: str) -> tuple[str, str] | None:
    """Convert a GEDCOM date to the project's value and precision, or None."""
    value = " ".join(text.upper().split())
    between = re.fullmatch(r"(?:BET (.+) AND (.+)|FROM (.+) TO (.+))", value)
    if between:
        ends = [_simple_date(part) for part in between.groups() if part]
        result = (f"{ends[0][0]}/{ends[1][0]}", "range") if all(ends) else None
    else:
        prefix = re.match(r"(ABT|EST|CAL|BEF|AFT) ", value)
        simple = _simple_date(value[prefix.end():] if prefix else value)
        precision = {"BEF": "before", "AFT": "after"}.get(prefix[1], "circa") if prefix else None
        result = (simple[0], precision or simple[1]) if simple else None
    return result if result and is_valid_date(*result) else None


def _records(text: str):
    """Yield each top-level record as nested (tag, value, children) nodes."""
    root: list = []
    stack: list[tuple[int, list]] = [(-1, root)]
    for number, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        match = re.match(r"\s*(\d+) (?:(@[^@]+@) )?(\S+)(?: (.*))?$", line)
        if match is None:
            raise ValueError(f"Line {number} is not valid GEDCOM.")
        level = int(match[1])
        node = (match[3], match[4] or "", [], match[2])
        while stack[-1][0] >= level:
            stack.pop()
        stack[-1][1].append(node)
        stack.append((level, node[2]))
    return root


def parse_gedcom(text: str) -> Tree:
    tree = Tree()
    records = _records(text.lstrip("\ufeff"))
    if not records or records[0][0] != "HEAD" or records[-1][0] != "TRLR":
        raise ValueError("The file is not a complete GEDCOM export.")

    def child(node, tag):
        return next((item[1] for item in node[2] if item[0] == tag), None)

    def fact(node, owner):
        raw = child(node, "DATE")
        date = parse_date(raw) if raw else None
        if raw and date is None:
            tree.problems.append(f"{owner}: the {node[0]} date {raw!r} could not be read, so it was skipped.")
        value = _clean(node[1])
        return Fact(date, _clean(child(node, "PLAC")), None if value == "Y" else value)

    by_pointer = {}
    for record in records:
        if record[0] != "INDI":
            continue
        name = _clean((child(record, "NAME") or "").replace("/", " ")) or "Name not recorded"
        identifier = _clean(child(record, "_FSFTID"))
        if identifier is None:
            tree.problems.append(f"{name} has no FamilySearch ID, so they were skipped.")
            continue
        name_node = next((item for item in record[2] if item[0] == "NAME"), ("NAME", "", [], None))
        person = Person(identifier, name, _clean(child(name_node, "GIVN")),
                        _clean(child(name_node, "SURN")), _clean(child(record, "SEX")))
        for item in record[2]:
            if item[0] in VITALS or item[0] in SINGLE_EVENTS or item[0] in OTHER_EVENTS:
                person.facts.setdefault(item[0], []).append(fact(item, name))
            elif item[0] not in IGNORED_TAGS:
                person.other_tags.add(item[0])
        by_pointer[record[3]] = identifier
        tree.people[identifier] = person
    for record in records:
        if record[0] != "FAM":
            continue
        parents = [by_pointer[item[1]] for item in record[2]
                   if item[0] in {"HUSB", "WIFE"} and item[1] in by_pointer]
        for item in record[2]:
            if item[0] == "CHIL" and item[1] in by_pointer:
                tree.parent_links.update((parent, by_pointer[item[1]]) for parent in parents)
        if len(parents) == 2:
            marriage = next((item for item in record[2] if item[0] == "MARR"), None)
            names = " and ".join(tree.people[parent].name for parent in parents)
            tree.couples[tuple(parents)] = fact(marriage, names) if marriage else Fact()
    return tree


def _show(date: tuple[str, str] | None) -> str:
    if date is None:
        return "not recorded"
    value, precision = date
    return value if precision in {"exact", "year", "month"} else f"{precision} {value}"


class Importer:
    """Apply the difference between two exports to a working database copy."""

    def __init__(self, connection, base: Tree, new: Tree, same_as=None, new_people=()):
        self.db = connection
        self.base = base
        self.new = new
        self.same_as = dict(same_as or {})
        self.new_people = set(new_people)
        self.report = Report(notes=list(new.problems))
        self.cited: dict[tuple[str, str], str] = {}
        self.person_ids = {
            row[0][len(ID_PREFIX):]: row[1]
            for row in connection.execute(
                "SELECT locator, person_id FROM person_sources WHERE locator LIKE ?",
                (f"{ID_PREFIX}%",),
            )
        }
        self.places = {
            _name_key(row["place_name"]): row["location_id"]
            for row in list_records(connection, "locations")
        }

    def run(self) -> Report:
        for identifier in (set(self.same_as) | self.new_people) - set(self.new.people):
            raise ValueError(f"{identifier} is not in the new export.")
        created = self._match_people()
        for identifier, person in self.new.people.items():
            if identifier in self.person_ids:
                self._sync_person(person, identifier in created)
        self._sync_parents()
        self._sync_couples()
        self._report_removed()
        self._write_citations()
        return self.report

    # Shared helpers

    def _name(self, person_id: str) -> str:
        return get_record(self.db, "people", person_id)["primary_name"]

    def _place_id(self, place: str | None) -> str | None:
        if place is None:
            return None
        key = _name_key(place)
        if key not in self.places:
            self.places[key] = create_record(self.db, "locations", {"place_name": place})
        return self.places[key]

    def _place(self, location_id: str | None) -> str | None:
        if location_id is None:
            return None
        return _clean(get_record(self.db, "locations", location_id)["place_name"])

    def _should_update(self, label: str, old, new, local, show=str) -> bool:
        """Accept a FamilySearch change only where the local value was not edited."""
        def key(value):
            return _name_key(value) if isinstance(value, str) else value
        if new is None or key(new) == key(old) or key(new) == key(local):
            return False
        before = show(local) if local is not None else "not recorded"
        if key(local) == key(old):
            self.report.changes.append(f"{label}: {before} → {show(new)}")
            return True
        self.report.conflicts.append(f"{label}: yours is {before}; FamilySearch says {show(new)}")
        return False

    def _events(self, person_id: str, event_type: str) -> list[dict]:
        return [event for event in list_records(self.db, "events")
                if event["person_id"] == person_id and event["event_type"] == event_type
                and event["research_status"] not in {"Rejected", "Disputed"}]

    def _create_event(self, person_id, event_type, fact: Fact, identifier, description=None):
        event_id = create_record(self.db, "events", {
            "person_id": person_id, "event_type": event_type,
            "event_date": fact.date and fact.date[0], "date_precision": fact.date and fact.date[1],
            "location_id": self._place_id(fact.place), "description": description or fact.value,
            "research_status": "Verified",
        })
        self.cited[("event", event_id)] = identifier

    def _write_citations(self) -> None:
        if not self.cited:
            return
        today = datetime.now().date().isoformat()
        source_id = create_record(self.db, "sources", {
            "source_type": "online family tree",
            "title_or_description": f"FamilySearch family tree export (GEDCOM), imported {today}",
            "creator_or_archive": "FamilySearch Family Tree", "record_date": today, "access_date": today,
        })
        for (kind, record_id), identifier in self.cited.items():
            add_citation(self.db, kind, record_id, source_id, ID_PREFIX + identifier)

    # People

    def _possible_matches(self, person: Person) -> list[dict]:
        born = person.first("BIRT").date
        matches = []
        for other in list_records(self.db, "people"):
            other_born = other["birth_date"]
            same_name = _name_key(other["primary_name"]) == _name_key(person.name)
            close = not born or not other_born or abs(int(born[0][:4]) - int(other_born[:4])) <= 2
            same_birth = (born and born[1] == "exact" and born[0] == other_born
                          and _name_key(other["surname"]) == _name_key(person.surname))
            if (same_name and close) or same_birth:
                matches.append(other)
        return matches

    def _match_people(self) -> set[str]:
        created = set()
        for identifier, person in self.new.people.items():
            if identifier in self.person_ids:
                continue
            if identifier in self.same_as:
                person_id = self.same_as[identifier]
                if get_record(self.db, "people", person_id) is None:
                    raise ValueError(f"{person_id} is not a person in the database.")
                self.person_ids[identifier] = person_id
                self.cited[("person", person_id)] = identifier
                self.report.changes.append(
                    f"{person.name} ({identifier}) linked to {self._name(person_id)} ({person_id})")
                continue
            if identifier in self.base.people and identifier not in self.new_people:
                self.report.notes.append(f"{person.name} ({identifier}) was left out of the database earlier.")
                continue
            matches = [] if identifier in self.new_people else self._possible_matches(person)
            if matches:
                known = ", ".join(
                    f"{other['primary_name']} (born {other['birth_date'] or 'unknown'}, {other['person_id']})"
                    for other in matches)
                self.report.questions.append(
                    f"{person.name} (born {_show(person.first('BIRT').date)}, {identifier}) may already be here as "
                    f"{known}. Add --same-as {identifier}={matches[0]['person_id']} if so, "
                    f"or --new-person {identifier} if not.")
                continue
            self.person_ids[identifier] = self._create_person(person)
            created.add(identifier)
        return created

    def _create_person(self, person: Person) -> str:
        birth, death = person.first("BIRT"), person.first("DEAT")
        undated_death = "DEAT" in person.facts and not (death.date or death.place)
        person_id = create_record(self.db, "people", {
            "primary_name": person.name, "given_names": person.given, "surname": person.surname,
            "sex_or_recorded_gender": person.sex,
            "birth_date": birth.date and birth.date[0], "birth_date_precision": birth.date and birth.date[1],
            "birth_place_id": self._place_id(birth.place),
            "death_date": death.date and death.date[0], "death_date_precision": death.date and death.date[1],
            "death_place_id": self._place_id(death.place),
            "notes": DECEASED_NOTE if undated_death else None, "research_status": "Verified",
        })
        self.cited[("person", person_id)] = person.familysearch_id
        self.report.changes.append(
            f"New person: {person.name}, born {_show(birth.date)} ({person.familysearch_id})")
        for tag, event_type in VITALS.items():
            fact = person.first(tag)
            if fact.date or fact.place:
                self._create_event(person_id, event_type, fact, person.familysearch_id)
        return person_id

    def _sync_person(self, person: Person, created: bool) -> None:
        identifier = person.familysearch_id
        person_id = self.person_ids[identifier]
        base = self.base.people.get(identifier) or Person(identifier, "", None, None, None)
        if not created:
            record = get_record(self.db, "people", person_id)
            # A profile seen for the first time never renames someone already here.
            if base.name and self._should_update(
                    f"{record['primary_name']}, name", base.name, person.name, record["primary_name"]):
                update_record(self.db, "people", person_id, {
                    "primary_name": person.name, "given_names": person.given, "surname": person.surname})
                self.cited[("person", person_id)] = identifier
            for tag, event_type in VITALS.items():
                self._sync_vital(person_id, event_type, base.first(tag), person.first(tag), identifier)
            self._sync_undated_death(person_id, base, person)
        for tag, event_type in SINGLE_EVENTS.items():
            if tag in person.facts:
                self._sync_event(person_id, event_type, base.first(tag), person.first(tag), identifier)
        for tag, event_type in OTHER_EVENTS.items():
            known = base.facts.get(tag, [])
            for fact in person.facts.get(tag, []):
                local = [(event["event_date"], _name_key(self._place(event["location_id"])))
                         for event in self._events(person_id, event_type)]
                if fact in known or (fact.date and fact.date[0], _name_key(fact.place)) in local:
                    continue
                self._create_event(person_id, event_type, fact, identifier)
                self.report.changes.append(
                    f"{self._name(person_id)}, new {event_type}: "
                    + (", ".join(filter(None, [fact.value, fact.date and _show(fact.date), fact.place]))
                       or "no details"))
        for tag in sorted(person.other_tags - base.other_tags):
            self.report.notes.append(f"{person.name}: {tag} details in the export are not imported.")

    def _changed_fields(self, label, old: Fact, new: Fact, local: Fact) -> dict:
        changed = {}
        if self._should_update(f"{label} date", old.date, new.date, local.date, _show):
            changed["date"] = new.date
        if self._should_update(f"{label} place", old.place, new.place, local.place):
            changed["place"] = self._place_id(new.place)
        return changed

    def _sync_vital(self, person_id, event_type, old: Fact, new: Fact, identifier) -> None:
        record = get_record(self.db, "people", person_id)
        date = record[f"{event_type}_date"]
        local = Fact(date and (date, record[f"{event_type}_date_precision"]),
                     self._place(record[f"{event_type}_place_id"]))
        changed = self._changed_fields(f"{record['primary_name']}, {event_type}", old, new, local)
        if not changed:
            return
        fields, event_fields = {}, {}
        if "date" in changed:
            fields[f"{event_type}_date"], fields[f"{event_type}_date_precision"] = changed["date"]
            event_fields["event_date"], event_fields["date_precision"] = changed["date"]
        if "place" in changed:
            fields[f"{event_type}_place_id"] = event_fields["location_id"] = changed["place"]
        if event_type == "death" and record["notes"]:
            fields["notes"] = record["notes"].replace(DECEASED_NOTE, "")
        update_record(self.db, "people", person_id, fields)
        self.cited[("person", person_id)] = identifier
        existing = self._events(person_id, event_type)
        if existing:
            update_record(self.db, "events", existing[0]["event_id"], event_fields)
            self.cited[("event", existing[0]["event_id"])] = identifier
        else:
            self._create_event(person_id, event_type, Fact(
                changed.get("date", local.date), new.place if "place" in changed else local.place), identifier)

    def _sync_undated_death(self, person_id, base: Person, person: Person) -> None:
        death = person.first("DEAT")
        if "DEAT" in base.facts or "DEAT" not in person.facts or death.date or death.place:
            return
        record = get_record(self.db, "people", person_id)
        notes = record["notes"] or ""
        if record["death_date"] or record["death_place_id"] or DECEASED_NOTE in notes:
            return
        update_record(self.db, "people", person_id, {"notes": f"{notes}\n\n{DECEASED_NOTE}".strip()})
        self.cited[("person", person_id)] = person.familysearch_id
        self.report.changes.append(f"{record['primary_name']}: now marked as deceased")

    def _sync_event(self, person_id, event_type, old: Fact, new: Fact, identifier) -> None:
        existing = self._events(person_id, event_type)
        event = existing[0] if existing else None
        local = Fact(
            (event["event_date"], event["date_precision"]) if event and event["event_date"] else None,
            self._place(event["location_id"]) if event else None)
        changed = self._changed_fields(f"{self._name(person_id)}, {event_type}", old, new, local)
        if not changed:
            return
        if event is None:
            self._create_event(person_id, event_type, Fact(
                changed.get("date"), new.place if "place" in changed else None), identifier)
            return
        fields = {}
        if "date" in changed:
            fields["event_date"], fields["date_precision"] = changed["date"]
        if "place" in changed:
            fields["location_id"] = changed["place"]
        update_record(self.db, "events", event["event_id"], fields)
        self.cited[("event", event["event_id"])] = identifier

    # Family links

    def _pair(self, first: str, second: str) -> tuple[str, str] | None:
        pair = self.person_ids.get(first), self.person_ids.get(second)
        return pair if all(pair) and pair[0] != pair[1] else None

    def _links(self, link_type: str) -> list[dict]:
        return [link for link in list_records(self.db, "relationships")
                if link["relationship_type"] == link_type and link["research_status"] != "Rejected"]

    def _sync_parents(self) -> None:
        for parent, child in sorted(self.new.parent_links - self.base.parent_links):
            pair = self._pair(parent, child)
            if pair is None:
                continue
            links = self._links("parent-child")
            if any((link["person_1_id"], link["person_2_id"]) == pair for link in links):
                continue
            label = f"{self._name(pair[0])} as a parent of {self._name(pair[1])}"
            if sum(link["person_2_id"] == pair[1] for link in links) >= 2:
                self.report.conflicts.append(f"{label}: not added, because two parents are already recorded")
                continue
            link_id = create_record(self.db, "relationships", {
                "person_1_id": pair[0], "person_2_id": pair[1],
                "relationship_type": "parent-child", "research_status": "Verified"})
            self.cited[("relationship", link_id)] = child
            self.report.changes.append(f"New family link: {label}")

    def _sync_couples(self) -> None:
        for couple, marriage in self.new.couples.items():
            pair = self._pair(*couple)
            if pair is None:
                continue
            old = self.base.couples.get(couple, self.base.couples.get(couple[::-1]))
            link = next((item for item in self._links("spouse")
                         if {item["person_1_id"], item["person_2_id"]} == set(pair)), None)
            names = f"{self._name(pair[0])} and {self._name(pair[1])}"
            if link is None:
                if old is not None:
                    continue
                link_id = create_record(self.db, "relationships", {
                    "person_1_id": pair[0], "person_2_id": pair[1], "relationship_type": "spouse",
                    "start_date": marriage.date and marriage.date[0], "research_status": "Verified"})
                self.cited[("relationship", link_id)] = couple[0]
                self.report.changes.append(f"New couple: {names}, married {_show(marriage.date)}")
                if marriage.date or marriage.place:
                    self._create_event(pair[0], "marriage", marriage, couple[0],
                                       f"Marriage to {self._name(pair[1])}.")
                continue
            event = next((item for person_id in pair for item in self._events(person_id, "marriage")
                          if link["start_date"] and item["event_date"] == link["start_date"]), None)
            local = Fact(
                link["start_date"] and (link["start_date"], event["date_precision"] if event
                                        else marriage.date[1] if marriage.date else "exact"),
                self._place(event["location_id"]) if event else None)
            changed = self._changed_fields(f"{names}, marriage", old or Fact(), marriage, local)
            if not changed:
                continue
            if "date" in changed:
                update_record(self.db, "relationships", link["relationship_id"], {"start_date": changed["date"][0]})
                self.cited[("relationship", link["relationship_id"])] = couple[0]
            if event is None:
                self._create_event(pair[0], "marriage", Fact(
                    changed.get("date", local.date), marriage.place),
                    couple[0], f"Marriage to {self._name(pair[1])}.")
                continue
            fields = {}
            if "date" in changed:
                fields["event_date"], fields["date_precision"] = changed["date"]
            if "place" in changed:
                fields["location_id"] = changed["place"]
            update_record(self.db, "events", event["event_id"], fields)
            self.cited[("event", event["event_id"])] = couple[0]

    def _report_removed(self) -> None:
        still_listed = {self.person_ids.get(identifier) for identifier in self.new.people}
        for identifier in sorted(set(self.base.people) - set(self.new.people)):
            person_id = self.person_ids.get(identifier)
            if person_id and person_id not in still_listed:
                self.report.notes.append(
                    f"{self._name(person_id)} ({identifier}) is no longer in the export; kept in the database.")
        current = {self._pair(*link) for link in self.new.parent_links}
        for link in sorted(self.base.parent_links - self.new.parent_links):
            pair = self._pair(*link)
            if pair and pair not in current and set(link) <= set(self.new.people):
                self.report.notes.append(
                    f"FamilySearch no longer lists {self._name(pair[0])} as a parent of "
                    f"{self._name(pair[1])}; the link was kept.")


def _copy_database(source: Path, target: Path) -> None:
    origin, copy = sqlite3.connect(source), sqlite3.connect(target)
    try:
        origin.backup(copy)
    finally:
        copy.close()
        origin.close()


def import_gedcom(
    database_path: Path,
    gedcom_path: Path,
    baseline_path: Path,
    *,
    apply: bool = False,
    same_as: dict[str, str] | None = None,
    new_people: tuple[str, ...] = (),
) -> tuple[Report, Path | None]:
    """Return the report and, when changes were applied, the backup path.

    Everything runs on a temporary copy. The real database is replaced only
    after the whole import has succeeded.
    """
    database_path = Path(database_path).expanduser().resolve()
    if not database_path.is_file():
        raise FileNotFoundError(f"Database does not exist: {database_path}")
    new_text = Path(gedcom_path).read_text(encoding="utf-8-sig")
    base = parse_gedcom(Path(baseline_path).read_text(encoding="utf-8-sig"))
    new = parse_gedcom(new_text)
    if not new.people:
        raise ValueError("No people with FamilySearch IDs were found in the export.")
    with tempfile.TemporaryDirectory(prefix="family-import-") as folder:
        work = Path(folder) / "work.sqlite3"
        _copy_database(database_path, work)
        initialize_database(work)
        connection = connect_database(work)
        try:
            report = Importer(connection, base, new, same_as, new_people).run()
            if connection.execute("PRAGMA foreign_key_check").fetchall():
                raise RuntimeError("The import produced broken links, so nothing was changed.")
        finally:
            connection.close()
        if not apply or report.questions:
            return report, None
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        backup = database_path.with_name(f"{database_path.stem}.before-import-{stamp}.sqlite3")
        _copy_database(database_path, backup)
        _copy_database(work, database_path)
    database_path.with_name(f"import-report-{stamp}.txt").write_text(report.text() + "\n", encoding="utf-8")
    Path(baseline_path).write_text(new_text, encoding="utf-8")
    return report, backup


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("gedcom", type=Path, help="the new FamilySearch export")
    parser.add_argument("--apply", action="store_true", help="save the changes; without this, only show them")
    parser.add_argument("--same-as", action="append", default=[], metavar="FSID=PERSON",
                        help="this FamilySearch profile is a person already in the database")
    parser.add_argument("--new-person", action="append", default=[], metavar="FSID",
                        help="this FamilySearch profile is a different person, so add them")
    parser.add_argument("--start-from", action="store_true",
                        help="record this file as already imported, without changing the database")
    parser.add_argument("--db-path", type=Path, default=default_database_path())
    args = parser.parse_args()
    baseline = args.db_path.expanduser().resolve().with_name(BASELINE_NAME)
    try:
        if args.start_from:
            if baseline.exists():
                raise FileExistsError(f"A previous import is already recorded: {baseline}")
            parse_gedcom(args.gedcom.read_text(encoding="utf-8-sig"))
            shutil.copyfile(args.gedcom, baseline)
            print(f"Recorded as the starting point: {baseline}")
            return 0
        if not baseline.is_file():
            raise FileNotFoundError(
                "No previous import is recorded. Run once with --start-from and the export already in the database.")
        if any("=" not in item for item in args.same_as):
            raise ValueError("Write --same-as as FSID=PERSON, for example ABCD-123=P000001.")
        report, backup = import_gedcom(
            args.db_path, args.gedcom, baseline, apply=args.apply,
            same_as=dict(item.split("=", 1) for item in args.same_as), new_people=tuple(args.new_person))
    except (OSError, UnicodeError, ValueError, RuntimeError, sqlite3.Error) as exc:
        parser.error(str(exc))
    print(report.text())
    if backup:
        print(f"\nSaved. Backup of the previous database: {backup}")
        print("Rebuild the website with: python scripts\\family_web.py --open")
    elif args.apply:
        print("\nNothing was saved. Answer the questions above, then run it again.")
        return 2
    else:
        print("\nPreview only; nothing was saved. Add --apply to save.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
