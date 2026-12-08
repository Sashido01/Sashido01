import tempfile
import unittest
from pathlib import Path
from check_profile import (validate, safe_external, internal, graph, svg_check,
                           heading_slug, validate_navigation)


class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for directory in ("", "assets"):
            for name in (("README", "PORTFOLIO", "AGENTS", "ACTIVITY", "CASES", "ECOSYSTEM") if not directory else ("README",)):
                self.write(f"{directory + '/' if directory else ''}{name}.md",
                           f"[English]({name}.en.md)\n\n# Русский\n")
                self.write(f"{directory + '/' if directory else ''}{name}.en.md",
                           f"[Русский]({name}.md)\n\n# English\n")
        for theme in ("dark", "light"):
            self.write(f"assets/test-{theme}.svg",
                       '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1"><path d="M0 0"/></svg>')
        for name in ("README.md", "README.en.md", "PORTFOLIO.md", "PORTFOLIO.en.md"):
            with (self.root / name).open("a", encoding="utf-8") as f:
                f.write('<picture><source media="(prefers-color-scheme: dark)" srcset="assets/test-dark.svg">'
                        '<source media="(prefers-color-scheme: light)" srcset="assets/test-light.svg">'
                        '<img src="assets/test-dark.svg" alt="Test"></picture>\n')
                top = "Русский" if not name.endswith(".en.md") else "English"
                target = name.replace("README", "PORTFOLIO") if name.startswith("README") else name.replace("PORTFOLIO", "README")
                f.write(f"\n[Related]({target})\n")
                suffix = ".en.md" if name.endswith(".en.md") else ".md"
                f.write(f"\n[Activity](ACTIVITY{suffix}) · [Cases](CASES{suffix}) · [Ecosystem](ECOSYSTEM{suffix})\n")
                f.write("\n" + " · ".join(
                    f"[Section {n}](#0{n}--section-{n})" for n in range(1, 6)
                ) + "\n")
                for n in range(1, 6):
                    f.write(f"\n## 0{n} / Section {n}\n")
                f.write(f"\n[Top](#{top.lower()})\n")

        for suffix in (".md", ".en.md"):
            for name in ("ACTIVITY", "CASES"):
                with (self.root / (name + suffix)).open("a", encoding="utf-8") as f:
                    f.write(f"\n[Ecosystem](ECOSYSTEM{suffix})\n")
            en = suffix == ".en.md"
            with (self.root / ("ECOSYSTEM" + suffix)).open("a", encoding="utf-8") as f:
                labels = ("Sashido01", "Engineering tools" if en else "Инструменты разработки",
                          "Applied projects" if en else "Прикладные проекты",
                          "TESSERA", "ScopeAnchor", "FlowParity", "YAPLIX", "tinvest-devkit", "21%")
                f.write("\n" + chr(96)*3 + "mermaid\ngraph TD\n")
                for node, label in zip("ABCDEFGHI", labels):
                    f.write(f'    {node}["{label}"]\n')
                for edge in ("A --> B", "A --> C", "B --> D", "B --> E", "B --> F",
                             "C --> G", "C --> H", "C --> I"):
                    f.write(f"    {edge}\n")
                f.write(chr(96)*3 + "\n")
                for page in ("README", "PORTFOLIO", "ACTIVITY", "CASES"):
                    f.write(f"[{page}]({page}{suffix})\n")
                for project in ("TESSERA", "ScopeAnchor", "FlowParity", "YAPLIX",
                                "tinvest-devkit", "21percent"):
                    f.write(f"[{project}](https://github.com/Sashido01/{project})\n")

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

    def test_heading_slug_unicode(self):
        self.assertEqual(heading_slug("01 / Ключевые проекты"), "01--ключевые-проекты")
        self.assertEqual(heading_slug("Engineering portfolio"), "engineering-portfolio")

    def test_navigation_missing_heading(self):
        p = self.root / "README.md"
        p.write_text(p.read_text(encoding="utf-8").replace("## 03 / Section 3", "## Section 3"),
                     encoding="utf-8")
        self.assertTrue(any("navigation heading" in e for e in self.errors()))

    def test_navigation_wrong_order(self):
        p = self.root / "README.md"
        p.write_text(p.read_text(encoding="utf-8").replace("#01--section-1)", "#02--section-2)"),
                     encoding="utf-8")
        self.assertTrue(any("five sections in order" in e for e in self.errors()))

    def test_navigation_duplicate_heading(self):
        p = self.root / "README.md"
        with p.open("a", encoding="utf-8") as f:
            f.write("\n## 03 / Section 3\n")
        self.assertTrue(any("duplicate or reordered" in e for e in self.errors()))

    def test_navigation_missing_fragment(self):
        p = self.root / "README.md"
        p.write_text(p.read_text(encoding="utf-8").replace("#03--section-3)", "#03--missing)"),
                     encoding="utf-8")
        self.assertTrue(any("missing navigation heading" in e for e in self.errors()))

    def test_navigation_wrong_top(self):
        p = self.root / "README.md"
        p.write_text(p.read_text(encoding="utf-8").replace("#русский)", "#01--section-1)"),
                     encoding="utf-8")
        self.assertTrue(any("return to top" in e for e in self.errors()))

    def test_navigation_legacy_anchor(self):
        p = self.root / "README.md"
        with p.open("a", encoding="utf-8") as f:
            f.write('\n<a name="portfolio-top"></a>\n')
        self.assertTrue(any("legacy navigation anchor" in e for e in self.errors()))

    def test_overview_missing_detail(self):
        p = self.root / "README.md"
        p.write_text(p.read_text(encoding="utf-8").replace("[Related](PORTFOLIO.md)", ""),
                     encoding="utf-8")
        self.assertTrue(any("missing full portfolio link" in e for e in self.errors()))

    def test_detail_missing_overview(self):
        p = self.root / "PORTFOLIO.md"
        p.write_text(p.read_text(encoding="utf-8").replace("[Related](README.md)", ""),
                     encoding="utf-8")
        self.assertTrue(any("missing overview return link" in e for e in self.errors()))

    def test_detail_bad_navigation(self):
        p = self.root / "PORTFOLIO.en.md"
        p.write_text(p.read_text(encoding="utf-8").replace("#03--section-3)", "#03--missing)"),
                     encoding="utf-8")
        self.assertTrue(any("missing navigation heading" in e for e in self.errors()))

    def test_overview_heading_jump(self):
        p = self.root / "README.md"
        p.write_text(p.read_text(encoding="utf-8").replace("# Русский\n", "# Русский\n\n### Skipped\n"),
                     encoding="utf-8")
        self.assertTrue(any("skipped heading level" in e for e in self.errors()))

    def test_overview_long_form(self):
        p = self.root / "README.md"
        with p.open("a", encoding="utf-8") as f:
            f.write("\n<!-- public-stats:start -->\n")
        self.assertTrue(any("long-form content" in e for e in self.errors()))

    def test_overview_word_budget(self):
        p = self.root / "README.md"
        with p.open("a", encoding="utf-8") as f:
            f.write(" word" * 451)
        self.assertTrue(any("450-word budget" in e for e in self.errors()))

    def test_overview_graphic_limit(self):
        p = self.root / "README.md"
        with p.open("a", encoding="utf-8") as f:
            f.write("\n<picture></picture>" * 4)
        self.assertTrue(any("too many graphic blocks" in e for e in self.errors()))

    def test_missing_activity_link(self):
        p = self.root / "README.md"
        p.write_text(p.read_text(encoding="utf-8").replace("[Activity](ACTIVITY.md)", ""),
                     encoding="utf-8")
        self.assertTrue(any("missing activity or case studies link" in e for e in self.errors()))

    def test_ecosystem_missing_overview_link(self):
        p = self.root / "README.md"
        p.write_text(p.read_text(encoding="utf-8").replace("[Ecosystem](ECOSYSTEM.md)", ""),
                     encoding="utf-8")
        self.assertTrue(any("missing ecosystem link" in e for e in self.errors()))

    def test_ecosystem_missing_project(self):
        p = self.root / "ECOSYSTEM.md"
        p.write_text(p.read_text(encoding="utf-8").replace("[TESSERA](https://github.com/Sashido01/TESSERA)", ""),
                     encoding="utf-8")
        self.assertTrue(any("missing ecosystem project link" in e for e in self.errors()))

    def test_ecosystem_extra_dependency(self):
        p = self.root / "ECOSYSTEM.md"
        p.write_text(p.read_text(encoding="utf-8").replace("    C --> I", "    C --> I\n    H --> I"),
                     encoding="utf-8")
        self.assertTrue(any("unexpected ecosystem grouping" in e for e in self.errors()))

    def test_ecosystem_mislabeled_project(self):
        p = self.root / "ECOSYSTEM.en.md"
        p.write_text(p.read_text(encoding="utf-8").replace('D["TESSERA"]', 'D["ScopeAnchor"]'),
                     encoding="utf-8")
        self.assertTrue(any("unexpected ecosystem labels" in e for e in self.errors()))

    def test_ecosystem_labeled_dependency(self):
        p = self.root / "ECOSYSTEM.md"
        p.write_text(p.read_text(encoding="utf-8").replace("B --> D", "B -->|runtime| D"),
                     encoding="utf-8")
        self.assertTrue(any("unsupported ecosystem graph syntax" in e for e in self.errors()))

    def test_ecosystem_missing_return(self):
        p = self.root / "ECOSYSTEM.md"
        p.write_text(p.read_text(encoding="utf-8").replace("[CASES](CASES.md)", ""),
                     encoding="utf-8")
        self.assertTrue(any("missing ecosystem return navigation" in e for e in self.errors()))


if __name__ == "__main__":
    unittest.main()
