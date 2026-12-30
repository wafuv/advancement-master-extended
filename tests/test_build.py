"""Release invariants shared by all loaders."""

import hashlib
import json
import unittest
import zipfile
import build


class DistributionTests(unittest.TestCase):
    def test_licenses(self):
        for filename in (f"300-Million-Advancements-Mod-{build.GAME}.jar",
                         f"300-Million-Advancements-Datapack-{build.GAME}.zip", "fieldnotes.rules"):
            with zipfile.ZipFile(build.BUILD / filename) as archive:
                for name in ("LICENSE", "NOTICE.txt"):
                    self.assertEqual(archive.read(name), (build.ROOT / name).read_bytes())
                if filename.endswith(".jar"):
                    self.assertEqual(json.loads(archive.read("fabric.mod.json"))["license"], "MIT")
                    for name in ("mods.toml", "neoforge.mods.toml"):
                        self.assertIn(b'license="MIT"', archive.read("META-INF/" + name))

    def test_loader_metadata(self):
        with zipfile.ZipFile(
            build.BUILD / f"300-Million-Advancements-Mod-{build.GAME}.jar"
        ) as jar:
            self.assertIsNone(jar.testzip())
            self.assertEqual(
                json.loads(jar.read("fabric.mod.json"))["version"], build.VERSION
            )
            for name in ["mods.toml", "neoforge.mods.toml"]:
                self.assertIn(
                    f'version="{build.VERSION}"', jar.read("META-INF/" + name).decode()
                )
            mixins = json.loads(jar.read("fieldnotes.mixins.json"))
            for name in mixins["mixins"] + mixins["client"]:
                self.assertIn(f"dev/fieldnotes/mixin/{name}.class", jar.NameToInfo)
            self.assertEqual(
                jar.read("fieldnotes.sha256").decode(),
                hashlib.sha256(jar.read("fieldnotes.rules")).hexdigest(),
            )
            self.assertEqual(
                jar.read("notes.tsv"), (build.BUILD / "notes.tsv").read_bytes()
            )

    def test_catalog(self):
        with (build.BUILD / "notes.tsv").open(encoding="utf8") as stream:
            for _ in range(17 + 302 + 31 + 32 + 1000):
                self.assertTrue(next(stream).strip())
            ids = [row.split("\t", 3)[2] for row in stream]
        self.assertEqual(len(ids), 320000)
        self.assertEqual(len(set(ids)), len(ids))
        self.assertEqual(len(ids) + 60 * 1000**2 + 242 * 31 * 32 * 1000, 300384000)
        self.assertEqual(ids[-3:], ["finale/1", "finale/2", "finale/3"])
        self.assertEqual(
            (build.DATA / "ranks.bin").stat().st_size,
            2 * (320000 + 60 * 1000 + 40 * 31 * 32 + 1000),
        )

    def test_packs(self):
        with (
            zipfile.ZipFile(build.BUILD / f"300-Million-Advancements-Datapack-{build.GAME}.zip") as plain,
            zipfile.ZipFile(build.BUILD / "fieldnotes.rules") as embedded,
        ):
            self.assertEqual(plain.NameToInfo.keys(), embedded.NameToInfo.keys())
            self.assertEqual(len(plain.filelist), len(plain.NameToInfo))
            self.assertEqual(len(embedded.filelist), len(embedded.NameToInfo))
            prefix = "data/fieldnotes/advancement/"
            self.assertEqual(
                sum(name.startswith(prefix) for name in plain.NameToInfo), 320311
            )
            for name, entry in plain.NameToInfo.items():
                if entry.CRC == embedded.getinfo(name).CRC:
                    continue
                if name.startswith(prefix):
                    a, b = json.loads(plain.read(name)), json.loads(embedded.read(name))
                    for key in ("parent", "display"):
                        a.pop(key, None)
                        b.pop(key, None)
                    self.assertEqual(a, b, name)
                else:
                    self.assertIn("/win/", name)
                    if "/eight/win/" in name and int(name.split("/")[-1].split(".")[0]) > 140:
                        self.assertIn(b"tellraw", plain.read(name))
                        self.assertEqual(embedded.read(name), b"# Handled by the client")
                        continue
                    for pack in (plain, embedded):
                        self.assertIn(b"advancement grant", pack.read(name))
