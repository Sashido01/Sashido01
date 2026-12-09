"""Package the exact validated static website for an explicit versioned release."""
import argparse
import hashlib
import io
import re
import subprocess
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_STORED

import build_website as site

ROOT = site.ROOT


def version(root):
    value = (root / "VERSION").read_text(encoding="utf-8").strip()
    if not re.fullmatch(r"(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)", value):
        raise ValueError("invalid release version")
    for name in ("CHANGELOG.md", "CHANGELOG.en.md"):
        if f"## v{value}\n" not in (root / name).read_text(encoding="utf-8"):
            raise ValueError("version missing in changelog")
    return value


def archive(root, source):
    outputs = site.assemble(root, source)
    target = io.BytesIO()
    with ZipFile(target, "w", compression=ZIP_STORED) as z:
        for name, data in sorted(outputs.items()):
            info = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            info.compress_type = ZIP_STORED
            z.writestr(info, data)
    data = target.getvalue()
    with ZipFile(io.BytesIO(data)) as z:
        if z.namelist() != sorted(outputs) or z.testzip() is not None:
            raise ValueError("invalid archive")
        if any(z.read(name) != content for name, content in outputs.items()):
            raise ValueError("archive content mismatch")
    return data


def package(root, source, output):
    root, output = root.resolve(), output.resolve()
    if output.exists() or output.is_relative_to(root):
        raise ValueError("output must be a new directory outside the repository")
    head = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    if head != source:
        raise ValueError("source is not the checked-out commit")
    if subprocess.check_output(["git", "-C", str(root), "status", "--porcelain"], text=True).strip():
        raise ValueError("source checkout is not clean")
    name = f"TalonSQU-site-v{version(root)}.zip"
    data = archive(root, source)
    digest = hashlib.sha256(data).hexdigest()
    output.mkdir(parents=True)
    (output / name).write_bytes(data)
    (output / (name + ".sha256")).write_text(f"{digest}  {name}\n", encoding="ascii", newline="\n")
    print(f"Release archive: {name}, {len(data)} bytes, SHA-256 {digest}")
    return name, digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    package(ROOT, args.source, args.output)


if __name__ == "__main__":
    main()
