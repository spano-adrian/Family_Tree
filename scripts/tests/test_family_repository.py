import sqlite3
import tempfile
import unittest
from pathlib import Path

from scripts.family_db import connect_database, initialize_database
from scripts.family_repository import (
    add_citation,
    create_record,
    get_record,
    list_citations,
    update_citation,
    update_record,
)


class FamilyRepositoryTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temporary_directory.name) / "test.sqlite3"
        initialize_database(self.database_path)
        self.connection = connect_database(self.database_path)

    def tearDown(self):
        self.connection.close()
        self.temporary_directory.cleanup()

    def test_creates_and_updates_records_without_changing_ids_or_status(self):
        location_id = create_record(
            self.connection,
            "locations",
            {"place_name": "Sampletown", "country": "Exampleland"},
        )
        person_id = create_record(
            self.connection,
            "people",
            {
                "primary_name": "Casey Example",
                "given_names": "Casey",
                "surname": "Example",
                "birth_date": "1928-06-02",
                "birth_date_precision": "exact",
                "birth_place_id": location_id,
                "research_status": "Possible",
            },
        )

        update_record(
            self.connection,
            "people",
            person_id,
            {"primary_name": "Casey A. Example"},
        )

        person = get_record(self.connection, "people", person_id)
        self.assertEqual("Casey A. Example", person["primary_name"])
        self.assertEqual("Possible", person["research_status"])
        self.assertEqual(location_id, person["birth_place_id"])

    def test_rejects_invalid_dates_before_writing(self):
        with self.assertRaisesRegex(ValueError, "invalid for precision"):
            create_record(
                self.connection,
                "people",
                {
                    "primary_name": "Fictional Person",
                    "birth_date": "1900-02-30",
                    "birth_date_precision": "exact",
                    "research_status": "Possible",
                },
            )

        self.assertIsNone(get_record(self.connection, "people", "P000001"))

    def test_relationship_constraints_and_citations_are_preserved(self):
        first_id = create_record(
            self.connection,
            "people",
            {"primary_name": "First Example", "research_status": "Possible"},
        )
        second_id = create_record(
            self.connection,
            "people",
            {"primary_name": "Second Example", "research_status": "Possible"},
        )
        source_id = create_record(
            self.connection,
            "sources",
            {
                "source_type": "register",
                "title_or_description": "Fictional register",
            },
        )
        relationship_id = create_record(
            self.connection,
            "relationships",
            {
                "person_1_id": first_id,
                "person_2_id": second_id,
                "relationship_type": "parent-child",
                "research_status": "Possible",
            },
        )

        add_citation(
            self.connection,
            "relationship",
            relationship_id,
            source_id,
            "Entry 7",
            "Fictional locator",
        )
        citations = list_citations(self.connection)
        self.assertEqual(
            [{
                "record_type": "relationship",
                "record_id": relationship_id,
                "source_id": source_id,
                "locator": "Entry 7",
                "notes": "Fictional locator",
            }],
            citations,
        )

        update_citation(
            self.connection,
            "relationship",
            relationship_id,
            source_id,
            "Entry 7",
            "Entry 8",
            "Corrected fictional locator",
        )
        self.assertEqual("Entry 8", list_citations(self.connection)[0]["locator"])

        with self.assertRaises(sqlite3.IntegrityError):
            create_record(
                self.connection,
                "relationships",
                {
                    "person_1_id": first_id,
                    "person_2_id": first_id,
                    "relationship_type": "parent-child",
                    "research_status": "Possible",
                },
            )


if __name__ == "__main__":
    unittest.main()
