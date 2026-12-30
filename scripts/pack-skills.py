#!/usr/bin/env python3
"""Build deterministic SkillHub ZIPs for the four reviewed v0.2.0 skills."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parent.parent
NAMES = ("action-items", "csv-summary", "document-search", "text-stats")
FILES = ("SKILL.md", "skillbox.json")


def pack_all(destination):
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for name in NAMES:
        path = destination / f"{name}-0.2.0.zip"
        with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for filename in FILES:
                entry = zipfile.ZipInfo(filename, date_time=(2026, 12, 30, 0, 0, 0))
                entry.compress_type = zipfile.ZIP_DEFLATED
                entry.external_attr = 0o100644 << 16
                archive.writestr(entry, (ROOT / "skills" / name / filename).read_bytes())
        with zipfile.ZipFile(path) as archive:
            assert tuple(archive.namelist()) == FILES
            assert archive.testzip() is None
            for filename in FILES:
                assert archive.read(filename) == (ROOT / "skills" / name / filename).read_bytes()
        manifest[path.name] = {
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "size": path.stat().st_size,
        }
    (destination / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dest", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(pack_all(args.dest), indent=2))
