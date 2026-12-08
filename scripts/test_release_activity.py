import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import release_activity as activity


def row(project="YAPLIX", tag="v0.0.1", stamp="2026-10-29T19:08:28Z", pre=False):
    return {"project": project, "tag": tag, "published_at": stamp, "prerelease": pre}


def api_record(**changes):
    item = {"tag_name": "v0.0.1", "published_at": "2026-10-29T19:08:28Z",
            "draft": False, "prerelease": False,
            "html_url": activity.release_url("YAPLIX", "v0.0.1")}
    item.update(changes)
    return item


class ActivityTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        (self.root / "data").mkdir()
        self.rows = [row()]
        (self.root / activity.SNAPSHOT).write_text(
            json.dumps(self.rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        for name, ru in activity.PAGES:
            (self.root / name).write_text("Before\n" + activity.render(self.rows, ru) +
                                          "\nAfter\n", encoding="utf-8")
        (self.root / "README.md").write_text("Overview\n", encoding="utf-8")

    def test_check_and_no_change(self):
        self.assertEqual(activity.check(self.root), 1)
        with patch.object(activity, "collect", return_value=self.rows):
            self.assertEqual(activity.refresh(self.root), [])

    def test_refresh_preserves_other_content(self):
        updated = [row("21percent", "v0.1.0", "2026-12-03T10:06:01Z", True)]
        with patch.object(activity, "collect", return_value=updated):
            self.assertEqual(set(activity.refresh(self.root)),
                             {activity.SNAPSHOT, "ACTIVITY.md", "ACTIVITY.en.md"})
        self.assertEqual(activity.check(self.root), 1)
        self.assertEqual((self.root / "README.md").read_text(), "Overview\n")
        for name, ru in activity.PAGES:
            text = (self.root / name).read_text(encoding="utf-8")
            self.assertTrue(text.startswith("Before\n") and text.endswith("\nAfter\n"))
            self.assertIn("Предварительный" if ru else "Prerelease", text)

    def test_failure_leaves_snapshot_and_pages(self):
        before = {name: (self.root / name).read_bytes() for name in
                  (activity.SNAPSHOT, "ACTIVITY.md", "ACTIVITY.en.md")}
        with patch.object(activity, "collect", side_effect=OSError("network")):
            with self.assertRaises(OSError):
                activity.refresh(self.root)
        self.assertEqual(before, {name: (self.root / name).read_bytes() for name in before})

    def test_drafts_excluded(self):
        self.assertEqual(activity.normalize("YAPLIX", [api_record(draft=True)]), [])
        self.assertEqual(activity.normalize("YAPLIX", [api_record()]), self.rows)

    def test_untrusted_url_and_tag(self):
        for changes in ({"html_url": "https://evil.example/x"},
                        {"tag_name": "v0.0.1) [bad]"},
                        {"tag_name": "../x"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                activity.normalize("YAPLIX", [api_record(**changes)])

    def test_bad_metadata(self):
        for changes in ({"draft": "false"}, {"prerelease": 0},
                        {"published_at": "2026-02-30T00:00:00Z"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                activity.normalize("YAPLIX", [api_record(**changes)])
        with self.assertRaises(ValueError):
            activity.validate_row(row(project="private"))

    def test_order_duplicate_and_bound(self):
        newer = row("21percent", "v0.1.0", "2026-12-03T10:06:01Z")
        self.assertEqual(activity.order(self.rows + [newer]), [newer] + self.rows)
        for items in (self.rows + [newer], self.rows * 2, self.rows * 9):
            with self.assertRaises(ValueError):
                activity.validate_rows(items)

    def test_empty_snapshot(self):
        self.assertIn("No published releases", activity.render([], False))
        with patch.object(activity, "collect", return_value=[]):
            activity.refresh(self.root)
        self.assertEqual(activity.check(self.root), 0)

    def test_bad_marker_keeps_all_files(self):
        p = self.root / "ACTIVITY.en.md"
        p.write_text("Missing markers\n", encoding="utf-8")
        before = (self.root / activity.SNAPSHOT).read_bytes()
        with patch.object(activity, "collect", return_value=[]):
            with self.assertRaises(ValueError):
                activity.refresh(self.root)
        self.assertEqual((self.root / activity.SNAPSHOT).read_bytes(), before)

    def test_stale_page(self):
        p = self.root / "ACTIVITY.md"
        p.write_text(p.read_text(encoding="utf-8").replace("v0.0.1", "v0.0.2"),
                     encoding="utf-8")
        with self.assertRaises(ValueError):
            activity.check(self.root)


if __name__ == "__main__":
    unittest.main()
