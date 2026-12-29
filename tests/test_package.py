import json
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from scripts import package_plugin as p, toolkit as t


class Packaging(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.out = Path(work.name)
        self.lock = t.verify(t.ROOT)
        self.archive = p.build(t.ROOT, self.out)

    def test_reproducible(self):
        data = self.archive.read_bytes()
        self.assertEqual(data, p.build(t.ROOT, self.out).read_bytes())
        self.assertEqual(self.archive.with_suffix(".zip.sha256").read_text(),
                         f"{t.digest(data)}  {self.archive.name}\n")

    def test_manifest_and_every_resource(self):
        with ZipFile(self.archive) as z:
            plugin = json.loads(z.read("plugin.json"))
            self.assertEqual(plugin["name"], "asymmetri-engineering")
            self.assertEqual(plugin["version"], (t.ROOT / "VERSION").read_text().strip())
            wanted = {"plugin.json", "LICENSE", "HumanLayer-LICENSE"}
            for skill, files in self.lock["files"].items():
                for rel, sha in files.items():
                    name = f"skills/{skill}/{rel}"
                    wanted.add(name)
                    self.assertEqual(t.digest(z.read(name)), sha)
            self.assertEqual(sorted(wanted), sorted(z.namelist()))
            self.assertTrue(all(i.external_attr >> 16 == 0o100644 for i in z.infolist()))

    def test_reject_extra_file(self):
        with ZipFile(self.archive, "a") as z:
            z.writestr("unreviewed", "extra")
        with self.assertRaises(ValueError):
            p.validate(self.archive, p.payload(t.ROOT, self.lock, "0.2.0"))
