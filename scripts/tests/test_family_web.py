import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from scripts.family_db import ROOT, connect_database, initialize_database
from scripts.family_web import (
    DECEASED_NOTE,
    REPORT_MARKER,
    _inline_script,
    load_report_data,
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


if __name__ == "__main__":
    unittest.main()
