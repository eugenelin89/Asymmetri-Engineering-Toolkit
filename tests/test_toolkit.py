import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from scripts import toolkit as t


class Toolkit(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dst = Path(tmp.name) / "copy"
        subprocess.run(["python3", str(t.ROOT/"scripts/toolkit.py"), "export", str(self.dst)], check=True)
        self.lock = t.verify(self.dst)

    def test_drift(self):
        (self.dst/t.SKILLS/"tdd/tests.md").write_text("changed")
        with self.assertRaises(ValueError):
            t.verify(self.dst)

    def test_invalid_paths_and_dependencies(self):
        paths = ["./"+p for p in self.lock["paths"].values()]
        for bad in [paths+["./skills/engineering/../escape"], paths+[paths[0]],
                    [p for p in paths if not p.endswith("/grilling")]]:
            with self.assertRaises(ValueError):
                t.manifest(json.dumps(dict(version="1.2.3", license="MIT", skills=bad)))

    def test_candidate(self):
        src = self.dst.parent / "source"
        src.mkdir()
        def git(*args):
            return t.git(src, *args)
        git("init", "-q")
        for n, p in self.lock["paths"].items():
            shutil.copytree(self.dst/t.SKILLS/n, src/p)
        (src/".claude-plugin").mkdir()
        shutil.copy(self.dst/t.NOTICES/"plugin.json", src/t.MANIFEST)
        shutil.copy(self.dst/t.NOTICES/"LICENSE", src/"LICENSE")
        sample = src/self.lock["paths"]["tdd"]/"SKILL.md"
        sample.write_text(sample.read_text()+"\nTest change\n")
        def save():
            git("add", "-f", ".")
            git("-c", "user.email=test@example.invalid", "-c", "user.name=Test", "commit", "-qm", "fixture")
        save()
        t.sync(self.dst, src)
        updated = t.verify(self.dst)
        self.assertNotEqual(self.lock["files"]["tdd"], updated["files"]["tdd"])
        self.assertEqual(updated["revision"], git("rev-parse", "HEAD").decode().strip())
        (src/"LICENSE").write_text("changed")
        save()
        with self.assertRaises(ValueError):
            t.sync(self.dst, src)
        self.assertEqual(t.verify(self.dst), updated)
