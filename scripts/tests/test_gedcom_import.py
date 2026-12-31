import tempfile
import unittest
from pathlib import Path

from scripts.family_db import connect_database, initialize_database
from scripts.family_repository import list_records, update_record
from scripts.gedcom_import import import_gedcom, parse_date, parse_gedcom


def person(number, identifier, name, *lines):
    return "\n".join([f"0 @I{number}@ INDI", f"1 NAME {name}", f"2 GIVN {name.split(' /')[0]}",
                      f"2 SURN {name.split('/')[1]}", "1 SEX F", f"1 _FSFTID {identifier}", *lines])


def gedcom(*records):
    return "\n".join(["0 HEAD", "1 CHAR UTF-8", *records, "0 TRLR"]) + "\n"


ADA = ("1 BIRT", "2 DATE 12 MAR 1900", "2 PLAC Sampletown, Exampleland")
FAMILY = "0 @F1@ FAM\n1 HUSB @I2@\n1 WIFE @I1@\n1 MARR\n2 DATE 1925"
START = (person(1, "AAAA-111", "Ada /Example/", *ADA),
         person(2, "BBBB-222", "Bruno /Example/", "1 BIRT", "2 DATE 1898"))


class GedcomImportTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.database = self.folder / "fictional.sqlite3"
        self.baseline = self.folder / "last.ged"
        self.export = self.folder / "new.ged"
        initialize_database(self.database)
        self.baseline.write_text(gedcom(), encoding="utf-8")
        self._import(gedcom(*START, FAMILY), apply=True)

    def _import(self, text, **options):
        self.export.write_text(text, encoding="utf-8")
        return import_gedcom(self.database, self.export, self.baseline, **options)

    def _query(self, action):
        connection = connect_database(self.database)
        try:
            return action(connection)
        finally:
            connection.close()

    def _rows(self, table):
        return self._query(lambda connection: list_records(connection, table))

    def test_first_import_adds_people_links_events_and_citations(self):
        people = self._rows("people")
        self.assertEqual(["Ada Example", "Bruno Example"], [row["primary_name"] for row in people])
        self.assertEqual(("1900-03-12", "exact"), (people[0]["birth_date"], people[0]["birth_date_precision"]))
        self.assertEqual("1925", self._rows("relationships")[0]["start_date"])
        self.assertEqual(["birth", "birth", "marriage"], sorted(row["event_type"] for row in self._rows("events")))
        self.assertEqual(3, self._query(
            lambda connection: connection.execute("SELECT COUNT(*) FROM event_sources").fetchone()[0]))

    def test_same_file_again_changes_nothing(self):
        report, _ = self._import(gedcom(*START, FAMILY))
        self.assertEqual("Nothing has changed since the last import.", report.text())

    def test_preview_does_not_touch_database_or_baseline(self):
        before = self.baseline.read_text(encoding="utf-8"), self._rows("people")
        changed = person(2, "BBBB-222", "Bruno /Example/", "1 BIRT", "2 DATE 1897")
        report, backup = self._import(gedcom(START[0], changed, FAMILY))
        self.assertEqual(["Bruno Example, birth date: 1898 → 1897"], report.changes)
        self.assertIsNone(backup)
        self.assertEqual(before, (self.baseline.read_text(encoding="utf-8"), self._rows("people")))

    def test_applied_change_updates_person_and_event_and_keeps_backup(self):
        changed = person(2, "BBBB-222", "Bruno /Example/", "1 BIRT", "2 DATE 1897")
        _, backup = self._import(gedcom(START[0], changed, FAMILY), apply=True)
        self.assertTrue(backup.is_file())
        self.assertEqual("1897", self._rows("people")[1]["birth_date"])
        births = [row["event_date"] for row in self._rows("events") if row["event_type"] == "birth"]
        self.assertEqual(["1897", "1900-03-12"], sorted(births))

    def test_local_corrections_survive(self):
        self._query(lambda connection: update_record(
            connection, "people", "P000002", {"birth_date": "1899", "birth_date_precision": "year"}))
        self.assertEqual("Nothing has changed since the last import.",
                         self._import(gedcom(*START, FAMILY))[0].text())
        changed = person(2, "BBBB-222", "Bruno /Example/", "1 BIRT", "2 DATE 1897")
        report, _ = self._import(gedcom(START[0], changed, FAMILY), apply=True)
        self.assertEqual([], report.changes)
        self.assertEqual(["Bruno Example, birth date: yours is 1899; FamilySearch says 1897"], report.conflicts)
        self.assertEqual("1899", self._rows("people")[1]["birth_date"])

    def test_possible_duplicate_blocks_apply_until_decided(self):
        twin = person(3, "CCCC-333", "Ada /Example/", "1 BIRT", "2 DATE 1901")
        text = gedcom(*START, twin, FAMILY)
        report, backup = self._import(text, apply=True)
        self.assertEqual(1, len(report.questions))
        self.assertIsNone(backup)
        self.assertEqual(2, len(self._rows("people")))

        report, _ = self._import(text, new_people=("CCCC-333",))
        self.assertIn("New person: Ada Example", report.text())
        report, _ = self._import(text, apply=True, same_as={"CCCC-333": "P000001"})
        self.assertEqual([], report.questions)
        self.assertEqual(2, len(self._rows("people")))
        self.assertEqual("1900-03-12", self._rows("people")[0]["birth_date"])

    def test_linking_a_duplicate_profile_keeps_the_existing_name(self):
        other = person(3, "CCCC-333", "Adela /Example/", *ADA)
        text = gedcom(*START, other, FAMILY)
        self.assertEqual(1, len(self._import(text)[0].questions))
        self._import(text, apply=True, same_as={"CCCC-333": "P000001"})
        self.assertEqual("Ada Example", self._rows("people")[0]["primary_name"])

    def test_new_child_is_linked_and_removed_people_are_kept(self):
        child = person(3, "CCCC-333", "Casey /Example/", "1 BIRT", "2 DATE ABT 1928", "1 DEAT", "1 OCCU Teacher")
        self._import(gedcom(*START, child, FAMILY + "\n1 CHIL @I3@"), apply=True)
        links = [(row["person_1_id"], row["person_2_id"]) for row in self._rows("relationships")
                 if row["relationship_type"] == "parent-child"]
        self.assertEqual([("P000001", "P000003"), ("P000002", "P000003")], sorted(links))
        casey = self._rows("people")[2]
        self.assertEqual("circa", casey["birth_date_precision"])
        self.assertIn("deceased", casey["notes"])
        self.assertIn("Teacher", [row["description"] for row in self._rows("events")])

        report, _ = self._import(gedcom(*START, FAMILY), apply=True)
        self.assertEqual([], report.changes)
        self.assertIn("no longer in the export", report.notes[0])
        self.assertEqual(3, len(self._rows("people")))

    def test_third_parent_is_reported_not_added(self):
        child = person(3, "CCCC-333", "Casey /Example/")
        family = FAMILY + "\n1 CHIL @I3@"
        self._import(gedcom(*START, child, family), apply=True)
        other = person(4, "DDDD-444", "Dana /Sample/")
        extra = "0 @F2@ FAM\n1 HUSB @I4@\n1 CHIL @I3@"
        report, _ = self._import(gedcom(*START, child, other, family, extra))
        self.assertIn("two parents are already recorded", report.conflicts[0])

    def test_marriage_change_updates_link_and_event(self):
        self._import(gedcom(*START, FAMILY.replace("2 DATE 1925", "2 DATE 4 MAY 1925\n2 PLAC Sampletown")), apply=True)
        self.assertEqual("1925-05-04", self._rows("relationships")[0]["start_date"])
        marriages = [row for row in self._rows("events") if row["event_type"] == "marriage"]
        self.assertEqual(["1925-05-04"], [row["event_date"] for row in marriages])
        self.assertIsNotNone(marriages[0]["location_id"])

    def test_dates_and_incomplete_files(self):
        for text, expected in {
            "29 AUG 1969": ("1969-08-29", "exact"), "AUG 1969": ("1969-08", "month"), "1969": ("1969", "year"),
            "ABT 1870": ("1870", "circa"), "BEF 1870": ("1870", "before"), "AFT MAR 1870": ("1870-03", "after"),
            "BET 1870 AND 1875": ("1870/1875", "range"), "31 FEB 1900": None, "(unknown)": None,
        }.items():
            with self.subTest(text):
                self.assertEqual(expected, parse_date(text))
        with self.assertRaisesRegex(ValueError, "not a complete GEDCOM"):
            parse_gedcom(gedcom(*START).replace("0 TRLR", ""))


if __name__ == "__main__":
    unittest.main()
