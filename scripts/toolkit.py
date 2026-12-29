"""Manage only upstream-owned files. Never run downloaded scripts."""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = Path(".agents/skills")
NOTICES = Path("third_party/mattpocock")
LOCK = Path("skills.lock.json")
SOURCE = "https://github.com/mattpocock/skills"
MANIFEST = ".claude-plugin/plugin.json"
DEPS = {
    "grill-me": ["grilling"],
    "grill-with-docs": ["grilling", "domain-modeling"],
    "triage": ["grilling", "domain-modeling"],
    "improve-codebase-architecture": ["codebase-design", "grilling", "domain-modeling"],
    "tdd": ["codebase-design"],
    "implement": ["tdd", "code-review"],
    "implement-spec": ["tdd", "code-review"],
    "wayfinder": ["research", "prototype", "grilling", "domain-modeling"],
    "retro": ["writing-for-agents"],
}


def check(ok, message):
    if not ok:
        raise ValueError(message)


def manifest(data):
    obj = json.loads(data)
    check(obj["license"] == "MIT", "Review upstream license change")
    check(re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", obj["version"]), "Review version")
    result = {}
    for path in obj["skills"]:
        match = re.fullmatch(r"\./skills/(engineering|productivity)/([a-z0-9]+(?:-[a-z0-9]+)*)", path)
        check(match and match[2] not in result, "Invalid or duplicate skill path")
        result[match[2]] = path[2:]
    check("tdd" in result and "wait-what" in result, "Missing acceptance probes")
    for name, needs in DEPS.items():
        if name in result:
            check(set(needs) <= result.keys(), f"Missing dependency for {name}")
    return obj["version"], result


def digest(data):
    return hashlib.sha256(data).hexdigest()


def validate(name, files):
    check("agents/openai.yaml" in files and "SKILL.md" in files, f"Incomplete {name}")
    md = files["SKILL.md"].decode()
    parts = md.split("---", 2)
    check(len(parts) == 3 and not parts[0] and parts[2].strip(), f"Invalid body for {name}")
    check(re.findall(r"^name: (.+)$", parts[1], re.M) == [name], f"Name mismatch for {name}")
    check(re.search(r"^description: \S", parts[1], re.M), f"Missing description for {name}")
    for rel, data in files.items():
        check(all(re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", x) for x in rel.split("/")),
              "Unsafe resource path")
        check(len(data) <= 512000 and b"\0" not in data, f"Review binary or large file in {name}")
        data.decode()
    return {rel: digest(data) for rel, data in sorted(files.items())}


def read_tree(directory):
    check(directory.is_dir() and not directory.is_symlink(), "Invalid directory")
    files = {}
    for f in directory.rglob("*"):
        check(not f.is_symlink(), "Symlink rejected")
        if f.is_file():
            check(not f.stat().st_mode & 0o111, "Review executable file")
            files[f.relative_to(directory).as_posix()] = f.read_bytes()
    return files


def hashes(root, sha):
    check(re.fullmatch("[0-9a-f]{40}", sha), "Invalid pin")
    notices = read_tree(root / NOTICES)
    version, paths = manifest(notices["plugin.json"])
    check(b"Matt Pocock" in notices["LICENSE"] and b"HumanLayer" in notices["HumanLayer-LICENSE"],
          "Missing copyright")
    check(set(paths) == {x.name for x in (root / SKILLS).iterdir()}, "Unexpected skill set")
    return dict(source=SOURCE, revision=sha, version=version, paths=paths,
                notices={p: digest(b) for p, b in notices.items()},
                files={n: validate(n, read_tree(root / SKILLS / n)) for n in paths})


def verify(root):
    locked = json.loads((root / LOCK).read_text())
    check(locked == hashes(root, locked["revision"]), "Drift from skills.lock.json")
    return locked


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args], timeout=60)


def sync(root, repo):
    old = verify(root) if (root / LOCK).exists() else None
    sha = git(repo, "rev-parse", "HEAD").decode().strip()
    def blob(path):
        return git(repo, "show", sha + ":" + path)
    raw, license_text = blob(MANIFEST), blob("LICENSE")
    version, paths = manifest(raw)
    if old:
        check(digest(license_text) == old["notices"]["LICENSE"], "Review upstream license manually")
    payload = {}
    for name, path in paths.items():
        files = {}
        for line in git(repo, "ls-tree", "-rz", sha, "--", path + "/").split(b"\0"):
            if not line:
                continue
            meta, full = line.decode().split("\t", 1)
            check(meta.startswith("100644 blob ") and full.startswith(path + "/"), "Unexpected Git mode or path")
            files[full[len(path)+1:]] = blob(full)
        validate(name, files)
        payload[name] = files
    dest = root / NOTICES
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "plugin.json").write_bytes(raw)
    (dest / "LICENSE").write_bytes(license_text)
    if old:
        for name in old["files"]:
            shutil.rmtree(root / SKILLS / name)
    for name, files in payload.items():
        for rel, data in files.items():
            target = root / SKILLS / name / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
    new = hashes(root, sha)
    (root / LOCK).write_text(json.dumps(new, indent=2, sort_keys=True) + "\n")
    verify(root)
    if old:
        print(f"Upstream {old['version']} → {version} · [compare]({SOURCE}/compare/{old['revision']}...{sha})")
        before, after = old["files"], new["files"]
        for label, names in [("Added", after.keys()-before.keys()), ("Removed", before.keys()-after.keys()),
                             ("Changed", [k for k in before.keys() & after.keys() if before[k]!=after[k]])]:
            print("\n" + label + " — " + (", ".join(sorted(names)) or "none"))
        print("\nCheck scripts, dependencies, credits and invocation changes before merging. "
              "Static checks do not establish live model behaviour.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["verify", "sync", "export"])
    parser.add_argument("path", type=Path, nargs="?")
    args = parser.parse_args()
    if args.command == "verify":
        result = verify(ROOT)
        print(len(result["files"]), "skills verified at", result["revision"])
    elif args.command == "sync":
        sync(ROOT, args.path)
    else:
        verify(ROOT)
        args.path.mkdir(parents=True, exist_ok=False)
        for directory in (SKILLS, NOTICES):
            shutil.copytree(ROOT / directory, args.path / directory)
        shutil.copy2(ROOT / LOCK, args.path / LOCK)
        verify(args.path)
