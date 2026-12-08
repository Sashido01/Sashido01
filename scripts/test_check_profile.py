import tempfile
import unittest
from pathlib import Path
from check_profile import validate, safe_external, internal, graph, svg_check


class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for directory in ("", "assets"):
            for name in (("README", "AGENTS") if not directory else ("README",)):
                self.write(f"{directory + '/' if directory else ''}{name}.md",
                           f"[English]({name}.en.md)\n\n# Русский\n")
                self.write(f"{directory + '/' if directory else ''}{name}.en.md",
                           f"[Русский]({name}.md)\n\n# English\n")
        for theme in ("dark", "light"):
            self.write(f"assets/test-{theme}.svg",
                       '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1"><path d="M0 0"/></svg>')
        for name in ("README.md", "README.en.md"):
            with (self.root / name).open("a", encoding="utf-8") as f:
                f.write('<picture><source media="(prefers-color-scheme: dark)" srcset="assets/test-dark.svg">'
                        '<source media="(prefers-color-scheme: light)" srcset="assets/test-light.svg">'
                        '<img src="assets/test-dark.svg" alt="Test"></picture>\n')

    def write(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def errors(self):
        return validate(self.root)[0]

    def test_valid(self):
        self.assertEqual(self.errors(), [])

    def test_missing_pair(self):
        (self.root / "AGENTS.en.md").unlink()
        self.assertTrue(any("missing language pair" in e for e in self.errors()))

    def test_missing_link(self):
        with (self.root / "AGENTS.md").open("a", encoding="utf-8") as f:
            f.write("[missing](missing.md)\n")
        self.assertTrue(any("missing or out-of-scope" in e for e in self.errors()))

    def test_link_parity(self):
        with (self.root / "AGENTS.md").open("a", encoding="utf-8") as f:
            f.write("[extra](README.md)\n")
        self.assertTrue(any("link targets differ" in e for e in self.errors()))

    def test_escape(self):
        with self.assertRaises(ValueError):
            internal(self.root, self.root / "README.md", "../outside")

    def test_external_allowlist(self):
        self.assertTrue(safe_external("https://github.com/Sashido01/TESSERA"))
        for url in ("http://github.com/x", "https://github.com.evil.example/x",
                    "https://user@github.com/x", "https://github.com/x?token=foo"):
            self.assertFalse(safe_external(url))

    def test_svg_active(self):
        p = self.root / "assets/test-dark.svg"
        p.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1"><script/></svg>')
        with self.assertRaises(ValueError):
            svg_check(p)

    def test_missing_theme(self):
        (self.root / "assets/test-light.svg").unlink()
        self.assertTrue(any("missing theme counterpart" in e for e in self.errors()))

    def test_bad_graph(self):
        fence = chr(96) * 3
        with self.assertRaises(ValueError):
            graph(fence + 'mermaid\n    A["Start"]\n    A --> B\n' + fence)

    def test_missing_alt(self):
        p = self.root / "README.md"
        p.write_text(p.read_text(encoding="utf-8").replace('alt="Test"', 'alt=""'), encoding="utf-8")
        self.assertTrue(any("text alternative" in e for e in self.errors()))

    def test_named_anchor_valid(self):
        for name in ("README.md", "README.en.md"):
            path = self.root / name
            with path.open("a", encoding="utf-8") as f:
                f.write('\n<a name="portfolio-top"></a>\n\n[Top](#portfolio-top)\n')
        self.assertEqual(self.errors(), [])

    def test_missing_named_anchor(self):
        path = self.root / "README.md"
        with path.open("a", encoding="utf-8") as f:
            f.write('\n[Missing](#portfolio-missing)\n')
        self.assertTrue(any("missing named anchor" in e for e in self.errors()))

    def test_duplicate_named_anchor(self):
        path = self.root / "README.md"
        with path.open("a", encoding="utf-8") as f:
            f.write('\n<a name="portfolio-top"></a>\n\n<a name="portfolio-top"></a>\n')
        self.assertTrue(any("duplicate named anchor" in e for e in self.errors()))

    def test_named_anchor_parity(self):
        path = self.root / "README.md"
        with path.open("a", encoding="utf-8") as f:
            f.write('\n<a name="portfolio-top"></a>\n')
        self.assertTrue(any("named anchors differ" in e for e in self.errors()))


if __name__ == "__main__":
    unittest.main()
