"""Build the personal plugin from the reviewed toolkit without running skill code."""
import json
import re
from pathlib import Path
from zipfile import ZipFile, ZipInfo

from scripts import toolkit as t

REPO = "https://github.com/eugenelin89/Asymmetri-Engineering-Toolkit"


def payload(root, lock, version):
    count = len(lock["files"])
    manifest = {
        "$schema": "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json",
        "name": "asymmetri-engineering", "version": version,
        "description": f"{count} Matt Pocock skills for engineering and productivity. "
                       f"Based on upstream {lock['version']}.",
        "license": "MIT", "repository": REPO,
        "extensions": {"com.openai": {"interface": {
            "displayName": "Asymmetri Engineering",
            "shortDescription": "Design, implement, test and review software",
            "developerName": "Asymmetri Labs"
        }}}
    }
    files = {"plugin.json": (json.dumps(manifest, indent=2) + "\n").encode()}
    for name in ("LICENSE", "HumanLayer-LICENSE"):
        files[name] = (root / t.NOTICES / name).read_bytes()
        t.check(t.digest(files[name]) == lock["notices"][name], "License changed")
    for skill, resources in lock["files"].items():
        for path, expected in resources.items():
            data = (root / t.SKILLS / skill / path).read_bytes()
            t.check(t.digest(data) == expected, "Resource changed")
            files[f"skills/{skill}/{path}"] = data
    return files


def validate(archive, expected):
    with ZipFile(archive) as z:
        t.check(sorted(z.namelist()) == sorted(expected), "Unexpected archive entries")
        for name, data in expected.items():
            t.check(z.read(name) == data, f"Content mismatch for {name}")


def build(root, out):
    lock = t.verify(root)
    version = (root / "VERSION").read_text().strip()
    t.check(re.fullmatch(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}", version),
            "Expected major.minor.patch")
    files = payload(root, lock, version)
    out.mkdir(parents=True, exist_ok=True)
    archive = out / f"Asymmetri-Engineering-{version}.zip"
    with ZipFile(archive, "w") as z:
        for name, data in sorted(files.items()):
            info = ZipInfo(name)  # Fixed timestamp, stored bytes, no host-specific extras.
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, data)
    validate(archive, files)
    checksum = t.digest(archive.read_bytes())
    archive.with_suffix(".zip.sha256").write_text(f"{checksum}  {archive.name}\n")
    print(f"{archive.name} | {len(lock['files'])} skills | {len(files)} files | {checksum}")
    return archive


if __name__ == "__main__":
    build(t.ROOT, t.ROOT / "dist")
