import io
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile, ZIP_STORED

import build_website as site
import package_website as release


class PackageTests(unittest.TestCase):
    def test_exact_reproducible_archive(self):
        source = "a" * 40
        a = release.archive(site.ROOT, source)
        self.assertEqual(a, release.archive(site.ROOT, source))
        expected = site.assemble(site.ROOT, source)
        with ZipFile(io.BytesIO(a)) as z:
            self.assertEqual(z.namelist(), sorted(expected))
            self.assertIsNone(z.testzip())
            for info in z.infolist():
                self.assertEqual(info.date_time, (1980, 1, 1, 0, 0, 0))
                self.assertEqual(info.compress_type, ZIP_STORED)
                self.assertEqual(z.read(info.filename), expected[info.filename])

    def test_version_matches_both_changelogs(self):
        self.assertRegex(release.version(site.ROOT), r"^\d+\.\d+\.\d+$")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "VERSION").write_text("0.1.0", encoding="utf-8")
            (root / "CHANGELOG.md").write_text("## v0.1.0\n", encoding="utf-8")
            (root / "CHANGELOG.en.md").write_text("## v0.0.1\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                release.version(root)
            (root / "VERSION").write_text("../0.1.0", encoding="utf-8")
            with self.assertRaises(ValueError):
                release.version(root)


if __name__ == "__main__":
    unittest.main()
