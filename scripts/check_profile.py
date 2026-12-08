"""Read-only checks for the profile's Markdown/HTML/SVG conventions."""
import argparse
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import unquote, urlsplit
from urllib.request import (HTTPRedirectHandler, ProxyHandler, Request,
                            build_opener)
from urllib.error import HTTPError, URLError

MD_LINK = re.compile(r'\[[^\]\n]+\]\(([^)\s]+)\)')
HTML_LINK = re.compile(r'\b(?:href|src|srcset)="([^"]+)"')
HEADING = re.compile(r'^(#{1,6})\s+', re.M)
TOP_HEADING = re.compile(r'^# ([^\n]+)$', re.M)
SECTION_HEADING = re.compile(r'^## (0[1-5]) / ([^\n]+)$', re.M)
HOSTS = {"github.com", "docs.github.com"}
OVERVIEWS = {"README.md": "PORTFOLIO.md", "README.en.md": "PORTFOLIO.en.md"}
PORTFOLIOS = set(OVERVIEWS) | set(OVERVIEWS.values())


def links(text):
    return MD_LINK.findall(text) + HTML_LINK.findall(text)


def pair(path):
    if path.name.endswith(".en.md"):
        return path.with_name(path.name[:-6] + ".md")
    return path.with_name(path.stem + ".en.md")


def canonical(path):
    return path.replace(".en.md", ".md")


def safe_external(url):
    p = urlsplit(url)
    return (p.scheme == "https" and p.netloc in HOSTS
            and not p.query and not p.fragment)


def heading_slug(title):
    """GitHub heading slugs for this profile's plain numbered headings."""
    if not re.fullmatch(r'[\w /-]+', title):
        raise ValueError("unsupported navigation heading")
    return title.lower().replace(" ", "-").replace("/", "")


def navigation_targets(text):
    """Map real Markdown headings to language-neutral section identities."""
    top = TOP_HEADING.findall(text)
    sections = SECTION_HEADING.findall(text)
    if len(top) != 1 or [n for n, _ in sections] != ["01", "02", "03", "04", "05"]:
        raise ValueError("missing, duplicate or reordered navigation heading")
    slugs = [heading_slug(f"{number} / {title}") for number, title in sections]
    slugs.append(heading_slug(top[0]))
    if len(slugs) != len(set(slugs)):
        raise ValueError("duplicate navigation heading slug")
    return dict(zip(("#" + slug for slug in slugs),
                    ("#section-01", "#section-02", "#section-03",
                     "#section-04", "#section-05", "#top")))


def fragment_target(targets, link):
    if link not in targets:
        raise ValueError("missing navigation heading")
    return targets[link]


def validate_navigation(text):
    if re.search(r'<a\s+name=["\']portfolio-', text, re.I):
        raise ValueError("legacy navigation anchor")
    targets = navigation_targets(text)
    fragments = [link for link in links(text) if link.startswith("#")]
    mapped = [fragment_target(targets, link) for link in fragments]
    if mapped != list(targets.values()):
        raise ValueError("navigation must link to five sections in order and return to top")
    return targets


def validate_portfolio_page(text, name):
    """Keep the landing pages compact and the detailed pages reachable."""
    levels = [len(h) for h in HEADING.findall(text)]
    if not levels or levels[0] != 1 or any(b > a + 1 for a, b in zip(levels, levels[1:])):
        raise ValueError("skipped heading level")
    suffix = ".en.md" if name.endswith(".en.md") else ".md"
    if not all(page + suffix in links(text) for page in ("ACTIVITY", "CASES")):
        raise ValueError("missing activity or case studies link")
    if "ECOSYSTEM" + suffix not in links(text):
        raise ValueError("missing ecosystem link")
    if name in OVERVIEWS:
        if OVERVIEWS[name] not in links(text):
            raise ValueError("missing full portfolio link")
        if "<!-- public-stats:" in text or "<table>" in text or graph(text):
            raise ValueError("long-form content belongs in full portfolio")
        if len(re.findall(r'<picture>[\s\S]*?</picture>', text)) > 4:
            raise ValueError("overview has too many graphic blocks")
        visible = re.sub(r"<[^>]*>", " ", text)
        visible = re.sub(r"https?://[^\s)]+", "", visible)
        if len(re.findall(r"\b\w+(?:[-']\w+)*\b", visible)) > 450:
            raise ValueError("overview exceeds 450-word budget")
    else:
        overview = next(k for k, v in OVERVIEWS.items() if v == name)
        if overview not in links(text):
            raise ValueError("missing overview return link")


def internal(root, document, link):
    p = urlsplit(link)
    if p.scheme or p.netloc or p.query or p.fragment or not p.path:
        raise ValueError("unsupported internal link")
    target = (document.parent / unquote(p.path)).resolve()
    if not target.is_relative_to(root) or not target.is_file():
        raise ValueError("missing or out-of-scope file")
    return target.relative_to(root).as_posix()


def graph(text):
    result = []
    for block in re.findall(r'(?m)^' + "\x60"*3 + r'mermaid\n([\s\S]*?)\n' + "\x60"*3, text):
        nodes = re.findall(r'^\s*([A-Z])[\[{]"', block, re.M)
        edges = re.findall(r'^\s*([A-Z])\s+-->(?:\|[^|\n]+\|)?\s+([A-Z])\s*$', block, re.M)
        if not nodes or len(nodes) != len(set(nodes)) or not edges:
            raise ValueError("unsupported Mermaid graph")
        if any(a not in nodes or b not in nodes for a, b in edges):
            raise ValueError("unknown Mermaid node")
        result.append((nodes, edges))
    return result


def validate_ecosystem(body, name):
    """Check the fixed thematic tree, not hypothetical project dependencies."""
    expected_nodes = list("ABCDEFGHI")
    expected_edges = [("A", "B"), ("A", "C"), ("B", "D"), ("B", "E"),
                      ("B", "F"), ("C", "G"), ("C", "H"), ("C", "I")]
    if graph(body) != [(expected_nodes, expected_edges)]:
        raise ValueError("unexpected ecosystem grouping")
    block = re.findall(r'(?m)^' + "\x60"*3 + r'mermaid\n([\s\S]*?)\n' + "\x60"*3, body)[0]
    labels = dict(re.findall(r'^\s*([A-I])\["([^"\n]+)"\]\s*$', block, re.M))
    en = name.endswith(".en.md")
    expected = dict(zip(expected_nodes, ("Sashido01",
                    "Engineering tools" if en else "Инструменты разработки",
                    "Applied projects" if en else "Прикладные проекты",
                    "TESSERA", "ScopeAnchor", "FlowParity", "YAPLIX",
                    "tinvest-devkit", "21%")))
    if labels != expected:
        raise ValueError("unexpected ecosystem labels")
    # Reject extra Mermaid syntax (including labeled dependencies or click directives).
    lines = ["graph TD"] + [f'    {node}["{expected[node]}"]' for node in expected_nodes]
    lines += [f"    {a} --> {b}" for a, b in expected_edges]
    if block != "\n".join(lines):
        raise ValueError("unsupported ecosystem graph syntax")
    from public_stats import OWNER, PROJECTS
    project_links = {f"https://github.com/{OWNER}/{p}" for p in PROJECTS}
    if not project_links <= set(links(body)):
        raise ValueError("missing ecosystem project link")
    suffix = ".en.md" if en else ".md"
    if not all(p + suffix in links(body) for p in ("README", "PORTFOLIO", "ACTIVITY", "CASES")):
        raise ValueError("missing ecosystem return navigation")


def svg_check(path):
    svg = ET.parse(path).getroot()
    if svg.tag != "{http://www.w3.org/2000/svg}svg" or not svg.get("viewBox"):
        raise ValueError("missing SVG namespace or viewBox")
    ids = set()
    references = []
    for node in svg.iter():
        tag = node.tag.rsplit("}", 1)[-1]
        if tag in {"script", "foreignObject", "image", "style", "animate", "set"}:
            raise ValueError("unsupported active SVG element")
        if node.get("id"):
            if node.get("id") in ids:
                raise ValueError("duplicate SVG id")
            ids.add(node.get("id"))
        for key, value in node.attrib.items():
            name = key.rsplit("}", 1)[-1].lower()
            if name.startswith("on") or name in {"href", "src", "style"}:
                raise ValueError("active or external SVG attribute")
            for ref in re.findall(r'url\(([^)]+)\)', value):
                if not ref.startswith("#"):
                    raise ValueError("external SVG reference")
                references.append(ref[1:])
    if not set(references) <= ids:
        raise ValueError("unresolved SVG reference")


def validate(root):
    root = root.resolve()
    errors, external, referenced = [], set(), set()
    docs = sorted(p for p in root.rglob("*.md")
                  if not any(x.startswith(".") for x in p.relative_to(root).parts))
    required = PORTFOLIOS | {"AGENTS.md", "AGENTS.en.md",
                            "assets/README.md", "assets/README.en.md",
                            "ACTIVITY.md", "ACTIVITY.en.md", "CASES.md", "CASES.en.md",
                            "ECOSYSTEM.md", "ECOSYSTEM.en.md"}
    if not required <= {p.relative_to(root).as_posix() for p in docs}:
        errors.append("missing required documents")
    texts, targets = {}, {}
    for doc in docs:
        try:
            if doc.is_symlink() or not doc.resolve().is_relative_to(root):
                raise ValueError("out-of-scope document")
            body = doc.read_text(encoding="utf-8")
            texts[doc] = body
            normalized = []
            fragments = {}
            if doc.relative_to(root).as_posix() in PORTFOLIOS:
                try:
                    fragments = validate_navigation(body)
                    validate_portfolio_page(body, doc.name)
                except ValueError as exc:
                    errors.append(f"{doc.relative_to(root)}: {exc}")
            if doc.relative_to(root).as_posix() in ("ECOSYSTEM.md", "ECOSYSTEM.en.md"):
                try:
                    validate_ecosystem(body, doc.name)
                except ValueError as exc:
                    errors.append(f"{doc.relative_to(root)}: {exc}")
            if doc.relative_to(root).as_posix() in ("ACTIVITY.md", "ACTIVITY.en.md", "CASES.md", "CASES.en.md"):
                suffix = ".en.md" if doc.name.endswith(".en.md") else ".md"
                if "ECOSYSTEM" + suffix not in links(body):
                    errors.append(f"{doc.relative_to(root)}: missing ecosystem link")
            for link in links(body):
                try:
                    if link.startswith("#"):
                        normalized.append(fragment_target(fragments, link))
                    elif urlsplit(link).scheme:
                        if not safe_external(link):
                            raise ValueError("unsupported external URL")
                        external.add(link)
                        normalized.append(link)
                    else:
                        target = internal(root, doc, link)
                        normalized.append(canonical(target))
                        referenced.add(target)
                except ValueError as exc:
                    errors.append(f"{doc.relative_to(root)}: {exc}: {link}")
            targets[doc] = normalized
            if pair(doc).name not in MD_LINK.findall("\n".join(body.splitlines()[:8])):
                errors.append(f"{doc.relative_to(root)}: missing language switch")
            graph(body)
        except (OSError, UnicodeError, ValueError) as exc:
            errors.append(f"{doc.relative_to(root)}: {exc}")
    for doc, body in texts.items():
        other = pair(doc)
        if other not in texts:
            errors.append(f"{doc.relative_to(root)}: missing language pair")
        elif not doc.name.endswith(".en.md"):
            if HEADING.findall(body) != HEADING.findall(texts[other]):
                errors.append(f"{doc.relative_to(root)}: heading structure differs")
            if targets[doc] != targets[other]:
                errors.append(f"{doc.relative_to(root)}: link targets differ")
            try:
                if graph(body) != graph(texts[other]):
                    errors.append(f"{doc.relative_to(root)}: Mermaid topology differs")
            except ValueError:
                pass  # reported during document validation
    assets = sorted((root / "assets").rglob("*.svg"))
    for path in assets:
        relative = path.relative_to(root).as_posix()
        try:
            if path.is_symlink() or not path.resolve().is_relative_to(root):
                raise ValueError("out-of-scope asset")
            svg_check(path)
            if relative not in referenced:
                raise ValueError("unreferenced SVG")
            if path.stem.endswith(("-dark", "-light")):
                suffix = "-light" if path.stem.endswith("-dark") else "-dark"
                other = path.with_name(path.stem.rsplit("-", 1)[0] + suffix + ".svg")
                if other not in assets:
                    raise ValueError("missing theme counterpart")
        except (OSError, ET.ParseError, ValueError) as exc:
            errors.append(f"{relative}: {exc}")
    for name in sorted(PORTFOLIOS):
        doc = root / name
        if doc in texts:
            pictures = re.findall(r'<picture>([\s\S]*?)</picture>', texts[doc])
            if not pictures:
                errors.append(f"{name}: missing picture blocks")
            for picture in pictures:
                if not all(token in picture for token in (
                    "prefers-color-scheme: dark", "prefers-color-scheme: light",
                    'srcset=', 'alt="'
                )) or not re.search(r'alt="[^"]+"', picture):
                    errors.append(f"{name}: incomplete theme or text alternative")
    return errors, external, len(docs), len(assets)


class SafeRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not safe_external(newurl):
            raise URLError("redirect outside allowed public URLs")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def check_external(urls):
    failures = []
    opener = build_opener(ProxyHandler({}), SafeRedirect())
    for url in sorted(urls):
        try:
            req = Request(url, headers={"User-Agent": "Sashido01-profile-link-check"})
            with opener.open(req, timeout=8) as response:
                if not 200 <= response.status < 300:
                    raise URLError(f"HTTP {response.status}")
            print(f"OK {url}")
        except HTTPError as exc:
            failures.append(f"{'BROKEN' if exc.code in (404, 410) else 'UNVERIFIED'} HTTP {exc.code}: {url}")
        except (OSError, URLError) as exc:
            failures.append(f"UNVERIFIED {type(exc).__name__}: {url}")
    return failures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--external", action="store_true")
    args = parser.parse_args()
    errors, urls, docs, assets = validate(args.root)
    print(f"Documents: {docs}; SVG: {assets}; unique external URLs: {len(urls)}")
    if args.external and not errors:
        errors.extend(check_external(urls))
    elif not args.external:
        print("External HTTP checks: NOT_RUN (use --external)")
    for error in errors:
        print(error, file=sys.stderr)
    print("FAIL" if errors else "PASS")
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
