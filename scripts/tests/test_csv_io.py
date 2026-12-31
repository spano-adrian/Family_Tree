import tempfile
import unittest
from pathlib import Path

from scripts.csv_io import read_csv, write_csv


class CsvIoTests(unittest.TestCase):
    def test_round_trip_preserves_headers_and_blank_values(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.csv"
            rows = [{"id": "P000001", "note": ""}]

            write_csv(path, ["id", "note"], rows)

            self.assertEqual((["id", "note"], rows), read_csv(path))

    def test_does_not_overwrite_existing_file_by_default(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.csv"
            path.write_text("id\nP000001\n", encoding="utf-8")

            with self.assertRaises(FileExistsError):
                write_csv(path, ["id"], [{"id": "P000002"}])

            self.assertEqual("id\nP000001\n", path.read_text(encoding="utf-8"))

    def test_rejects_duplicate_headers(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.csv"
            path.write_text("id,id\nP000001,P000002\n", encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "duplicate column"):
                read_csv(path)

    def test_rejects_rows_with_extra_columns(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.csv"
            path.write_text("id\nP000001,extra\n", encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "extra columns"):
                read_csv(path)

    def test_rejects_rows_with_missing_columns(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.csv"
            path.write_text("id,note\nP000001\n", encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "missing columns"):
                read_csv(path)


if __name__ == "__main__":
    unittest.main()
