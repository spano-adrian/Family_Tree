import io
import shutil
import tempfile
import unittest
from pathlib import Path

from scripts.csv_io import read_csv, write_csv
from scripts.timeline_report import (
    _ensure_output_is_not_input,
    timeline_rows,
    write_report,
)


ROOT = Path(__file__).resolve().parents[2]
TEMPLATES = ROOT / "data" / "templates"
EXAMPLES = ROOT / "data" / "examples"


class TimelineReportTests(unittest.TestCase):
    def test_events_are_sorted_and_joined_to_fictional_people_and_places(self):
        rows = timeline_rows(EXAMPLES, TEMPLATES)

        self.assertEqual(["E000001", "E000003", "E000002"], [row["event_id"] for row in rows])
        casey_birth = rows[1]
        self.assertEqual("Casey Example", casey_birth["person_name"])
        self.assertEqual("Sampletown", casey_birth["place_name"])
        self.assertEqual("S000002", casey_birth["source_ids"])

    def test_report_is_csv_with_stable_header(self):
        output = io.StringIO()
        write_report(output, timeline_rows(EXAMPLES, TEMPLATES))

        self.assertTrue(output.getvalue().startswith("event_id,event_date,date_precision,"))
        self.assertIn("Casey Example", output.getvalue())

    def test_refuses_to_report_an_invalid_dataset(self):
        with tempfile.TemporaryDirectory() as directory:
            data_dir = Path(directory) / "examples"
            shutil.copytree(EXAMPLES, data_dir)
            path = data_dir / "events.csv"
            headers, rows = read_csv(path)
            rows[0]["person_id"] = "P999999"
            write_csv(path, headers, rows, overwrite=True)

            with self.assertRaisesRegex(ValueError, "Dataset validation failed"):
                timeline_rows(data_dir, TEMPLATES)

    def test_refuses_to_replace_input_csv_even_with_overwrite(self):
        with self.assertRaisesRegex(ValueError, "cannot replace a data or template CSV"):
            _ensure_output_is_not_input(
                EXAMPLES / "events.csv",
                EXAMPLES,
                TEMPLATES,
            )


if __name__ == "__main__":
    unittest.main()
