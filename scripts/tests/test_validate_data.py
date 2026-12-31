import shutil
import tempfile
import unittest
from pathlib import Path

from scripts.csv_io import read_csv, write_csv
from scripts.validate_data import validate_dataset


ROOT = Path(__file__).resolve().parents[2]
TEMPLATES = ROOT / "data" / "templates"
EXAMPLES = ROOT / "data" / "examples"


class ValidateDataTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.data_dir = Path(self.temporary_directory.name) / "examples"
        shutil.copytree(EXAMPLES, self.data_dir)

    def tearDown(self):
        self.temporary_directory.cleanup()

    def _rewrite(self, filename, transform):
        path = self.data_dir / filename
        headers, rows = read_csv(path)
        write_csv(path, headers, transform(rows), overwrite=True)

    def test_fictional_example_dataset_is_valid(self):
        self.assertEqual([], validate_dataset(self.data_dir, TEMPLATES))

    def test_reports_duplicate_ids_and_unknown_relationship_people(self):
        self._rewrite(
            "relationships.csv",
            lambda rows: [
                rows[0],
                {**rows[1], "relationship_id": rows[0]["relationship_id"]},
                {**rows[2], "person_2_id": "P999999"},
            ],
        )

        errors = validate_dataset(self.data_dir, TEMPLATES)

        self.assertTrue(any("duplicate relationship_id" in error for error in errors))
        self.assertTrue(any("unknown people ID 'P999999'" in error for error in errors))

    def test_rejects_self_relationships(self):
        self._rewrite(
            "relationships.csv",
            lambda rows: [{**rows[0], "person_2_id": rows[0]["person_1_id"]}, *rows[1:]],
        )

        errors = validate_dataset(self.data_dir, TEMPLATES)

        self.assertTrue(any("cannot be related to themselves" in error for error in errors))

    def test_rejects_unknown_event_sources(self):
        self._rewrite(
            "events.csv",
            lambda rows: [{**rows[0], "source_ids": "S999999"}, *rows[1:]],
        )

        errors = validate_dataset(self.data_dir, TEMPLATES)

        self.assertTrue(any("unknown sources ID 'S999999'" in error for error in errors))

    def test_rejects_dates_that_conflict_with_precision(self):
        self._rewrite(
            "events.csv",
            lambda rows: [{**rows[0], "date_precision": "year"}, *rows[1:]],
        )

        errors = validate_dataset(self.data_dir, TEMPLATES)

        self.assertTrue(any("invalid for precision 'year'" in error for error in errors))

    def test_rejects_reversed_date_ranges(self):
        self._rewrite(
            "events.csv",
            lambda rows: [
                {**rows[0], "event_date": "1930/1920", "date_precision": "range"},
                *rows[1:],
            ],
        )

        errors = validate_dataset(self.data_dir, TEMPLATES)

        self.assertTrue(any("invalid for precision 'range'" in error for error in errors))

    def test_rejects_schema_drift(self):
        path = self.data_dir / "people.csv"
        path.write_text("person_id,primary_name\nP000001,Fictional Person\n", encoding="utf-8")

        errors = validate_dataset(self.data_dir, TEMPLATES)

        self.assertTrue(any("columns do not match" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
