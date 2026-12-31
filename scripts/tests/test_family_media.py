import base64
import io
import tempfile
import unittest
from pathlib import Path

from scripts.family_media import load_media

try:
    from PIL import Image
except ImportError:
    Image = None

PEOPLE = {"P000001", "P000002"}
PLACES = {"Sampletown": "L000001"}


class FamilyMediaTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.folder = self.root / "media"
        self.folder.mkdir()

    def write(self, name, text, encoding="utf-8"):
        (self.folder / name).write_text(text, encoding=encoding)

    def load(self):
        return load_media(self.folder, PEOPLE, PLACES)

    def decode(self, uri):
        return Image.open(io.BytesIO(base64.b64decode(uri.split(",", 1)[1])))

    def test_stories_need_a_known_person_and_text(self):
        self.write("a.md", "Person: P000001\nTitle: Early years\n\nFirst.\n\nSecond.\n", "utf-8-sig")
        self.write("template.md", "Person: \nTitle: \n\nWrite here.\n")
        self.write("notes.md", "Loose notes\n\nMore notes.\n")
        self.assertEqual(
            self.load()["stories"],
            {"P000001": [{"title": "Early years", "text": "First.\n\nSecond."}]},
        )
        self.write("b.md", "Person: P999999\n\nText.\n")
        with self.assertRaisesRegex(ValueError, "P999999"):
            self.load()

    def test_rejects_unknown_people_bad_dates_and_outside_files(self):
        (self.root / "outside.jpg").write_bytes(b"private")
        for row, message in (
            ("a.jpg,P999999,,,", "person IDs"),
            ("a.jpg,,,,", "person IDs"),
            ("a.jpg,P000001,,18/12/2018,", "write the date"),
            ("../outside.jpg,P000001,,,", "inside the media folder"),
            ("missing.jpg,P000001,,,", "does not exist"),
        ):
            with self.subTest(row=row):
                self.write("photos.csv", "file,people,caption,date,place\n" + row + "\n")
                with self.assertRaisesRegex(ValueError, message):
                    self.load()

    def test_rejects_wrong_columns(self):
        self.write("photos.csv", "file,caption\na.jpg,Hello\n")
        with self.assertRaisesRegex(ValueError, "columns"):
            self.load()

    @unittest.skipIf(Image is None, "Pillow is not installed")
    def test_photos_are_upright_smaller_and_without_metadata(self):
        exif = Image.Exif()
        exif[0x0112] = 6
        exif[0x010E] = "private note"
        Image.new("RGB", (3000, 1500), "navy").save(self.folder / "a.jpg", exif=exif)
        original = (self.folder / "a.jpg").read_bytes()
        self.write("photos.csv", "file;people;caption;date;place\n"
                   "a.jpg;P000001 P000002;Two, together;c. 2018;Sampletown\n", "utf-8-sig")
        self.write("portraits.csv", "person,file,x,y,size\nP000001,a.jpg,50,50,20\n")
        media = self.load()
        photo = media["photos"][0]
        self.assertEqual((photo["width"], photo["height"]), (700, 1400))
        self.assertEqual((photo["date"], photo["datePrecision"], photo["placeId"]), ("2018", "circa", "L000001"))
        self.assertEqual(photo["people"], ["P000001", "P000002"])
        self.assertEqual(len(self.decode(photo["src"]).getexif()), 0)
        self.assertEqual(self.decode(media["portraits"]["P000001"]).size, (192, 192))
        self.assertEqual((self.folder / "a.jpg").read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
