"""Bounded public GitHub Release activity, with deterministic bilingual output."""
import argparse
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.request import ProxyHandler, Request, build_opener

from public_stats import OWNER, PROJECTS, NoRedirect

LIMIT = 8
PER_PROJECT = 10
SNAPSHOT = "data/public-releases.json"
PAGES = (("ACTIVITY.md", True), ("ACTIVITY.en.md", False))
START = "<!-- release-activity:start -->"
END = "<!-- release-activity:end -->"
TAG = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}(?:/[A-Za-z0-9][A-Za-z0-9._-]{0,79}){0,2}")
STAMP = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")


def release_url(project, tag):
    return f"https://github.com/{OWNER}/{project}/releases/tag/{tag}"


def validate_row(row):
    if (not isinstance(row, dict)
            or set(row) != {"project", "tag", "published_at", "prerelease"}):
        raise ValueError("unexpected release fields")
    if row["project"] not in PROJECTS:
        raise ValueError("unexpected release project")
    if not isinstance(row["tag"], str) or not TAG.fullmatch(row["tag"]):
        raise ValueError("unsafe release tag")
    stamp = row["published_at"]
    if not isinstance(stamp, str) or not STAMP.fullmatch(stamp):
        raise ValueError("invalid publication timestamp")
    datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    if type(row["prerelease"]) is not bool:
        raise ValueError("invalid prerelease flag")
    return row


def order(rows):
    return sorted(rows, key=lambda row: (row["published_at"], row["project"],
                                         row["tag"]), reverse=True)


def validate_rows(rows):
    if not isinstance(rows, list) or len(rows) > LIMIT:
        raise ValueError("invalid release count")
    for row in rows:
        validate_row(row)
    keys = [(row["project"], row["tag"]) for row in rows]
    if len(set(keys)) != len(keys) or rows != order(rows):
        raise ValueError("duplicate or unordered releases")
    return rows


def normalize(project, payload):
    if not isinstance(payload, list) or len(payload) > PER_PROJECT:
        raise ValueError("invalid release response")
    rows = []
    for item in payload:
        if not isinstance(item, dict) or type(item.get("draft")) is not bool:
            raise ValueError("invalid draft flag")
        if item["draft"]:
            continue
        row = validate_row({"project": project, "tag": item.get("tag_name"),
                            "published_at": item.get("published_at"),
                            "prerelease": item.get("prerelease")})
        if item.get("html_url") != release_url(project, row["tag"]):
            raise ValueError("unexpected release URL")
        rows.append(row)
    return rows


def collect():
    opener = build_opener(ProxyHandler({}), NoRedirect())
    rows = []
    for project in PROJECTS:
        request = Request(
            f"https://api.github.com/repos/{OWNER}/{project}/releases?per_page={PER_PROJECT}",
            headers={"Accept": "application/vnd.github+json",
                     "User-Agent": "Sashido01-release-activity"})
        with opener.open(request, timeout=10) as response:
            if response.status != 200:
                raise ValueError("unexpected release HTTP status")
            content = response.read(2_000_001)
            if len(content) > 2_000_000:
                raise ValueError("oversized release response")
            rows.extend(normalize(project, json.loads(content)))
    keys = [(row["project"], row["tag"]) for row in rows]
    if len(set(keys)) != len(keys):
        raise ValueError("duplicate release records")
    return validate_rows(order(rows)[:LIMIT])


def render(rows, ru):
    validate_rows(rows)
    lines = [START, "## Публичные релизы" if ru else "## Public releases", "",
             "| Дата публикации (UTC) | Проект и версия | Тип |" if ru
             else "| Publication date (UTC) | Project and version | Type |",
             "| --- | --- | --- |"]
    for row in rows:
        project, tag = row["project"], row["tag"]
        kind = ("Предварительный" if ru else "Prerelease") if row["prerelease"] else (
            "Релиз" if ru else "Release")
        lines.append(f"| {row['published_at'][:10]} | [{project} {tag}]"
                     f"({release_url(project, tag)}) | {kind} |")
    if not rows:
        lines.append("| — | Нет опубликованных релизов в выборке | — |" if ru else
                     "| — | No published releases in the sample | — |")
    lines.append(END)
    return "\n".join(lines)


def safe_file(root, name):
    path = root / name
    if path.is_symlink() or not path.resolve().is_relative_to(root) or not path.is_file():
        raise ValueError(f"{name}: unsafe output path")
    return path


def prepare(root, rows):
    validate_rows(rows)
    updates = {SNAPSHOT: json.dumps(rows, ensure_ascii=False, indent=2) + "\n"}
    safe_file(root, SNAPSHOT)
    for name, ru in PAGES:
        source = safe_file(root, name).read_text(encoding="utf-8")
        if source.count(START) != 1 or source.count(END) != 1:
            raise ValueError("expected exactly one release activity block")
        before, tail = source.split(START)
        if END not in tail:
            raise ValueError("release markers out of order")
        _, after = tail.split(END)
        updates[name] = before + render(rows, ru) + after
    return updates


def check(root):
    root = root.resolve()
    rows = json.loads(safe_file(root, SNAPSHOT).read_text(encoding="utf-8"))
    for name, expected in prepare(root, rows).items():
        if safe_file(root, name).read_text(encoding="utf-8") != expected:
            raise ValueError(f"{name}: stale release activity")
    return len(rows)


def refresh(root):
    root = root.resolve()
    updates = prepare(root, collect())
    changed = []
    for name, value in updates.items():
        path = safe_file(root, name)
        if path.read_text(encoding="utf-8") != value:
            path.write_text(value, encoding="utf-8", newline="\n")
            changed.append(name)
    return changed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--refresh", action="store_true")
    args = parser.parse_args()
    try:
        if args.refresh:
            print("Release activity updated: " + (", ".join(refresh(args.root)) or "no changes"))
        print(f"Release activity: {check(args.root)} records; PASS")
    except (OSError, ValueError, TypeError) as exc:
        print(f"Release activity: FAIL ({type(exc).__name__}: {exc})")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
