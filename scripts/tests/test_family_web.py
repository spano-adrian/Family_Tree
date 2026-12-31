import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from scripts.family_db import ROOT, connect_database, initialize_database
from scripts.family_web import (
    DECEASED_NOTE,
    PUBLIC_REPORT_PATH,
    REPORT_MARKER,
    _inline_script,
    load_report_data,
    prepare_public,
    render_report,
    write_report,
)


class FamilyWebTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temporary_directory.name) / "fictional.sqlite3"
        initialize_database(self.database_path)
        connection = connect_database(self.database_path)
        try:
            connection.execute(
                "INSERT INTO locations (location_id, place_name, country) "
                "VALUES ('L000001', 'Sampletown', 'Exampleland')"
            )
            connection.execute(
                """
                INSERT INTO sources (
                    source_id, source_type, title_or_description,
                    repository_or_url, original_file_reference,
                    page_or_image_reference, reliability_notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "S000001",
                    "Fictional register",
                    "Ada Example birth record",
                    "javascript:alert(1)",
                    r"C:\private\fictional-original.pdf",
                    "Register p. 4",
                    "Fictional source for tests.",
                ),
            )
            connection.execute(
                """
                INSERT INTO people (
                    person_id, primary_name, given_names, surname, birth_date,
                    birth_date_precision, birth_place_id, notes, research_status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "P000001",
                    "</script><img src=x onerror=alert(1)>",
                    "Ada",
                    "Example",
                    "1900",
                    "year",
                    "L000001",
                    "Fictional note.",
                    "Possible",
                ),
            )
            connection.execute(
                """
                INSERT INTO events (
                    event_id, person_id, event_type, event_date, date_precision,
                    location_id, description, research_status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "E000001",
                    "P000001",
                    "birth",
                    "1900",
                    "year",
                    "L000001",
                    "Fictional event.",
                    "Possible",
                ),
            )
            connection.execute(
                "INSERT INTO person_sources (person_id, source_id, locator) "
                "VALUES ('P000001', 'S000001', 'Register p. 4')"
            )
            connection.execute(
                "INSERT INTO event_sources (event_id, source_id, locator) "
                "VALUES ('E000001', 'S000001', 'Register p. 4')"
            )
            connection.commit()
        finally:
            connection.close()

    def tearDown(self):
        self.temporary_directory.cleanup()

    def _report_data(self):
        connection = connect_database(self.database_path)
        try:
            return load_report_data(connection)
        finally:
            connection.close()

    def test_report_data_keeps_citations_but_excludes_private_file_paths(self):
        data = self._report_data()
        serialized = json.dumps(data)

        self.assertEqual("Possible", data["people"][0]["status"])
        self.assertEqual(1, len(data["people"][0]["citations"]))
        self.assertEqual("S000001", data["people"][0]["citations"][0]["sourceId"])
        self.assertEqual("Register p. 4", data["people"][0]["citations"][0]["locator"])
        self.assertIsNone(data["sources"][0]["url"])
        self.assertEqual("javascript:alert(1)", data["sources"][0]["repositoryOrUrl"])
        self.assertNotIn("original_file_reference", serialized)
        self.assertNotIn("fictional-original.pdf", serialized)

    def test_report_leaves_out_rejected_events(self):
        connection = connect_database(self.database_path)
        try:
            connection.execute(
                "INSERT INTO events (event_id, person_id, event_type, research_status) "
                "VALUES ('E000002', 'P000001', 'birth', 'Rejected')"
            )
            connection.commit()
        finally:
            connection.close()

        self.assertEqual(
            ["E000001"], [event["id"] for event in self._report_data()["events"]]
        )

    def test_report_shows_undated_deaths_as_deceased(self):
        self.assertFalse(self._report_data()["people"][0]["deceased"])
        connection = connect_database(self.database_path)
        try:
            connection.execute(
                "UPDATE people SET notes = ?", (f"{DECEASED_NOTE}\n\nFictional note.",)
            )
            connection.commit()
        finally:
            connection.close()

        person = self._report_data()["people"][0]
        self.assertTrue(person["deceased"])
        self.assertEqual("Fictional note.", person["notes"])

    def test_report_escapes_embedded_data_and_has_no_remote_assets(self):
        report = render_report(self._report_data())

        self.assertIn(REPORT_MARKER, report)
        self.assertIn(r"\u003c/script\u003e", report)
        self.assertNotIn("</script><img", report)
        self.assertIn("connect-src 'none'", report)
        self.assertNotIn("<script src=", report)
        self.assertIn("family-chart 0.9.0", report)
        self.assertIn("D3 7.9.0", report)
        self.assertIn("Copyright (c) 2021 Donat Soric", report)
        self.assertIn("Copyright 2010-2023 Mike Bostock", report)
        self.assertNotIn("fictional-original.pdf", report)

    def test_inline_vendor_script_cannot_close_its_script_element(self):
        vendor_script = Path(self.temporary_directory.name) / "vendor.js"
        vendor_script.write_text('const sample = "</SCRIPT>";', encoding="utf-8")

        inlined = _inline_script(vendor_script)

        self.assertNotIn("</script", inlined.lower())
        self.assertIn(r"<\/SCRIPT>", inlined)

    def test_report_writer_refuses_repository_paths_and_unrelated_files(self):
        data = self._report_data()
        with self.assertRaisesRegex(ValueError, "outside the Git repository"):
            write_report(data, ROOT / "private-family-atlas.html")

        existing_path = Path(self.temporary_directory.name) / "existing.html"
        existing_path.write_text("not a generated report", encoding="utf-8")
        with self.assertRaisesRegex(FileExistsError, "non-report file"):
            write_report(data, existing_path)

    def test_report_writer_can_refresh_its_own_generated_report(self):
        output_path = Path(self.temporary_directory.name) / "family-atlas.html"
        first = write_report(self._report_data(), output_path)
        refreshed = write_report(self._report_data(), output_path)

        self.assertEqual(first, refreshed)
        self.assertIn(REPORT_MARKER, output_path.read_text(encoding="utf-8")[:512])

    def test_only_places_with_coordinates_reach_the_map(self):
        connection = connect_database(self.database_path)
        try:
            with connection:
                connection.execute(
                    "INSERT INTO locations (location_id, place_name, modern_name, latitude, longitude, notes) "
                    "VALUES ('L000099', 'Old Sampleton, Exampleland', 'Sampleton', 1.5, 2.5, "
                    "'Country only: the exact place is not recorded.')"
                )
            places = load_report_data(connection)["places"]
        finally:
            connection.close()
        self.assertEqual(places, [{
            "id": "L000099", "name": "Old Sampleton, Exampleland", "label": "Sampleton",
            "latitude": 1.5, "longitude": 2.5, "countryOnly": True,
        }])

    def test_public_page_can_show_chosen_people_by_name_only(self):
        def build():
            def person(number, born=None, deceased=False):
                return {
                    "id": f"P{number}", "name": f"Person {number}", "nameVariants": "Nickname",
                    "birthDate": born, "birthPrecision": "exact", "birthPlace": "Sampletown",
                    "deceased": deceased, "notes": "Private note", "portrait": "data:x",
                    "stories": [{}], "citations": [{"sourceId": f"S{number}"}],
                }

            def event(number, kind="birth"):
                return {"personId": f"P{number}", "type": kind, "placeId": f"L{number}", "citations": []}

            return {
                "people": [person(1, "1990-01-02"), person(2, "1950", True), person(3),
                           person(4, "1960-05-06"), person(5, "1800")],
                "relationships": [{"person1Id": "P1", "person2Id": "P2", "startDate": "2010",
                                   "endDate": None, "notes": "x", "citations": []}],
                "events": [event(1), event(2), event(4, "burial")],
                "photos": [{"people": ["P1", "P2"], "placeId": "L9"}, {"people": ["P2"], "placeId": "L2"}],
                "places": [{"id": f"L{number}"} for number in (1, 2, 4, 9)],
                "sources": [{"id": f"S{number}"} for number in range(1, 6)],
            }

        data = build()
        prepare_public(data, {"P1", "P3"})
        living = data["people"][0]
        self.assertEqual(living["name"], "Person 1")
        self.assertTrue(living["nameOnly"])
        text = json.dumps([living, data["relationships"]])
        for private in ("1990", "Sampletown", "Nickname", "Private note", "data:x", "2010", "stories"):
            self.assertNotIn(private, text)
        self.assertEqual([event["personId"] for event in data["events"]], ["P2", "P4"])
        self.assertEqual([photo["people"] for photo in data["photos"]], [["P2"]])
        self.assertEqual([place["id"] for place in data["places"]], ["L2", "L4"])
        self.assertEqual([source["id"] for source in data["sources"]], ["S2", "S4", "S5"])
        data = build()
        prepare_public(data, set())
        self.assertEqual(data, {**build(), "public": True})
        with self.assertRaisesRegex(ValueError, "P999"):
            prepare_public(build(), {"P999"})

    def test_full_report_cannot_be_saved_as_the_public_page(self):
        with self.assertRaisesRegex(ValueError, "outside the Git repository"):
            write_report({"people": []}, PUBLIC_REPORT_PATH)
        with self.assertRaisesRegex(ValueError, "outside the Git repository"):
            write_report({"people": [], "public": True}, ROOT / "elsewhere.html")

    def test_tree_starts_from_the_youngest_person(self):
        connection = connect_database(self.database_path)
        try:
            with connection:
                connection.executemany(
                    "INSERT INTO people (person_id, primary_name, birth_date, birth_date_precision, research_status) "
                    "VALUES (?, ?, ?, ?, 'Possible')",
                    [("P000091", "Young Example", "2001-05-06", "exact"),
                     ("P000092", "Older Example", "2001", "year"),
                     ("P000093", "Undated Example", None, None)],
                )
            self.assertEqual(load_report_data(connection)["defaultPersonId"], "P000091")
        finally:
            connection.close()


if __name__ == "__main__":
    unittest.main()
