import sqlite3
import tempfile
import unittest
from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path

from scripts.family_db import (
    ROOT,
    _parser,
    connect_database,
    connect_readonly_database,
    import_csv_dataset,
    initialize_database,
)


TEMPLATES = ROOT / "data" / "templates"
EXAMPLES = ROOT / "data" / "examples"


class FamilyDatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temporary_directory.name) / "test.sqlite3"

    def tearDown(self):
        self.temporary_directory.cleanup()

    def test_initialization_is_idempotent(self):
        self.assertTrue(initialize_database(self.database_path))
        self.assertFalse(initialize_database(self.database_path))

        connection = connect_database(self.database_path)
        try:
            version = connection.execute(
                "SELECT version FROM schema_version WHERE singleton = 1"
            ).fetchone()[0]
        finally:
            connection.close()
        self.assertEqual(1, version)

    def test_imports_fictional_csv_with_normalized_source_links(self):
        counts = import_csv_dataset(self.database_path, EXAMPLES, TEMPLATES)

        self.assertEqual(
            {
                "people": 3,
                "relationships": 3,
                "events": 3,
                "locations": 1,
                "sources": 4,
            },
            counts,
        )
        connection = connect_database(self.database_path)
        try:
            self.assertEqual(
                ("Casey Example",),
                connection.execute(
                    "SELECT primary_name FROM people WHERE person_id = 'P000003'"
                ).fetchone(),
            )
            self.assertEqual(
                ("S000002", "Entry 2"),
                connection.execute(
                    "SELECT source_id, locator FROM event_sources "
                    "WHERE event_id = 'E000003'"
                ).fetchone(),
            )
            self.assertEqual(
                3,
                connection.execute("SELECT COUNT(*) FROM relationship_sources").fetchone()[0],
            )
            self.assertEqual([], connection.execute("PRAGMA foreign_key_check").fetchall())
        finally:
            connection.close()

    def test_import_refuses_nonempty_database_without_adding_duplicates(self):
        import_csv_dataset(self.database_path, EXAMPLES, TEMPLATES)

        with self.assertRaisesRegex(ValueError, "only into an empty database"):
            import_csv_dataset(self.database_path, EXAMPLES, TEMPLATES)

        connection = connect_database(self.database_path)
        try:
            count = connection.execute("SELECT COUNT(*) FROM people").fetchone()[0]
        finally:
            connection.close()
        self.assertEqual(3, count)

    def test_csv_import_requires_explicit_database_and_dataset_paths(self):
        with redirect_stderr(StringIO()):
            with self.assertRaises(SystemExit) as error:
                _parser().parse_args(["import-csv"])

        self.assertEqual(2, error.exception.code)

    def test_database_enforces_foreign_keys_and_no_self_relationships(self):
        initialize_database(self.database_path)
        connection = connect_database(self.database_path)
        try:
            with self.assertRaises(sqlite3.IntegrityError):
                connection.execute(
                    "INSERT INTO events "
                    "(event_id, person_id, event_type, research_status) "
                    "VALUES ('E000001', 'P999999', 'birth', 'Possible')"
                )
            with self.assertRaises(sqlite3.IntegrityError):
                connection.execute(
                    "INSERT INTO relationships "
                    "(relationship_id, person_1_id, person_2_id, "
                    "relationship_type, research_status) "
                    "VALUES ('R000001', 'P000001', 'P000001', "
                    "'parent-child', 'Possible')"
                )
        finally:
            connection.close()

    def test_readonly_connection_can_read_but_cannot_write(self):
        initialize_database(self.database_path)

        connection = connect_readonly_database(self.database_path)
        try:
            self.assertEqual(
                1,
                connection.execute(
                    "SELECT version FROM schema_version WHERE singleton = 1"
                ).fetchone()[0],
            )
            with self.assertRaises(sqlite3.OperationalError):
                connection.execute(
                    "INSERT INTO locations (location_id, place_name) "
                    "VALUES ('L000001', 'Sampletown')"
                )
        finally:
            connection.close()

    def test_database_path_must_be_outside_repository(self):
        database_path = ROOT / "must-not-create.sqlite3"

        with self.assertRaisesRegex(ValueError, "outside the Git repository"):
            initialize_database(database_path)

        self.assertFalse(database_path.exists())


if __name__ == "__main__":
    unittest.main()
