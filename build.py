"""Portable build for the universal mod and both versions of the rules."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parent
BUILD = ROOT / "build"
VERSION = "1.21.0-extended.1"
GAME = "26.4.1"
DATA = ROOT / "generator/data"
TOOLS = {
    "ecj.jar": (
        "https://repo.maven.apache.org/maven2/org/eclipse/jdt/ecj/3.45.0/ecj-3.45.0.jar",
        "c8f5e66787ea6e4e0394ba3051c86a4edc50683ce9850f71739646529a99a2d7",
    ),
    "mixin.jar": (
        "https://maven.minecraftforge.net/org/spongepowered/mixin/0.8.7/mixin-0.8.7.jar",
        "87aaa7ee080465ed7ea13616679534abcdbfdd636b4752d0eff0a00017e235c0",
    ),
    "neo.jar": (
        "https://maven.neoforged.net/releases/net/neoforged/fancymodloader/loader/13.0.5/loader-13.0.5.jar",
        "1342941e641a8dbb1438f04b522cd0a5fce82c8f109e13d94929fecffa5caf42",
    ),
}


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def tool(name):
    url, expected = TOOLS[name]
    path = BUILD / "tools" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        print("Downloading", url, flush=True)
        with urllib.request.urlopen(
            urllib.request.Request(url, headers={"User-Agent": "FieldNotes-Build/1.0"}),
            timeout=60,
        ) as response:
            path.write_bytes(response.read())
    if digest(path) != expected:
        raise SystemExit(
            f"Checksum mismatch for {path}. Remove this cached file and retry."
        )
    return path


def minecraft_dir():
    if sys.platform == "darwin":
        return Path.home() / "Library/Application Support/minecraft"
    if os.name == "nt":
        return Path(os.environ["APPDATA"]) / ".minecraft"
    return Path.home() / ".minecraft"


def compile_java(java, game, client, work):
    classes = work / "classes"
    classes.mkdir()
    version = json.loads(client.with_suffix(".json").read_text(encoding="utf8"))
    deps = [client, tool("neo.jar"), tool("mixin.jar")]
    for lib in version["libraries"]:
        artifact = lib.get("downloads", {}).get("artifact")
        if artifact:
            path = game / "libraries" / artifact["path"]
            if path.exists() and "natives-" not in path.name:
                deps.append(path)
    args = [
        "-25",
        "-encoding",
        "UTF-8",
        "-proc:none",
        "-nowarn",
        "-d",
        classes.as_posix(),
        "-cp",
        os.pathsep.join(p.as_posix() for p in deps),
    ]
    args.extend(p.as_posix() for p in sorted((ROOT / "src/main/java").rglob("*.java")))
    argfile = work / "compiler.args"
    argfile.write_text("\n".join('"' + arg + '"' for arg in args), encoding="utf8")
    subprocess.run([java, "-jar", tool("ecj.jar"), "@" + str(argfile)], check=True)
    return classes


def package(classes, rules, output):
    resources = ROOT / "src/main/resources"

    def add(name, value, compress=True):
        info = zipfile.ZipInfo(name)
        info.create_system = 3
        info.external_attr = 0o100644 << 16
        info.compress_type = zipfile.ZIP_DEFLATED if compress else zipfile.ZIP_STORED
        archive.writestr(info, value)

    with zipfile.ZipFile(output, "w") as archive:
        for name in ("LICENSE", "NOTICE.txt"):
            add(name, (ROOT / name).read_bytes())
        for path in sorted(resources.rglob("*")):
            if path.is_file():
                add(
                    path.relative_to(resources).as_posix(),
                    path.read_bytes().replace(b"@VERSION@", VERSION.encode()),
                )
        for path in sorted(classes.rglob("*.class")):
            add(path.relative_to(classes).as_posix(), path.read_bytes())
        pack = rules / "fieldnotes.rules"
        add("fieldnotes.rules", pack.read_bytes(), False)
        add("fieldnotes.sha256", digest(pack))
        add("notes.tsv", (rules / "notes.tsv").read_bytes())
        for name in ("ranks.bin", "props.txt", "jokes.txt"):
            add(name, (DATA / name).read_bytes())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "target", choices=["all", "pack", "mod", "test"], nargs="?", default="all"
    )
    parser.add_argument("--minecraft", type=Path, default=minecraft_dir())
    parser.add_argument("--java", default=os.environ.get("JAVA", "java"))
    parser.add_argument(
        "--force",
        action="store_true",
        help="Regenerate the catalog even if inputs match",
    )
    args = parser.parse_args()
    game = args.minecraft.expanduser().resolve()
    client = game / "versions" / GAME / (GAME + ".jar")
    if not client.is_file():
        raise SystemExit(
            f"Launch unmodified Minecraft Java {GAME} once or pass --minecraft PATH. Missing {client}"
        )
    BUILD.mkdir(exist_ok=True)
    inputs = sorted(
        p
        for p in (ROOT / "generator").rglob("*")
        if p.is_file() and "__pycache__" not in p.parts
    )
    inputs.extend([ROOT / "LICENSE", ROOT / "NOTICE.txt"])
    key = hashlib.sha256(
        (
            digest(client)
            + "".join(str(p.relative_to(ROOT).as_posix()) + digest(p) for p in inputs)
        ).encode()
    ).hexdigest()
    stamp = BUILD / "catalog.sha256"
    outputs = ["300-Million-Advancements-Datapack-" + GAME + ".zip", "fieldnotes.rules", "notes.tsv"]
    with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
        work = Path(tmp)
        if (
            args.force
            or not all((BUILD / n).exists() for n in outputs)
            or not stamp.exists()
            or stamp.read_text() != key
        ):
            env = dict(
                os.environ, VANILLA_DATA=str(client), PYTHONHASHSEED="0", PYTHONUTF8="1"
            )
            env.pop("PYTHONOPTIMIZE", None)
            subprocess.run(
                [sys.executable, "-m", "generator.export", work],
                env=env,
                cwd=ROOT,
                check=True,
            )
            for name in outputs:
                (work / name).replace(BUILD / name)
            stamp.write_text(key)
        if args.target != "pack":
            classes = compile_java(args.java, game, client, work)
            name = "300-Million-Advancements-Mod-" + GAME + ".jar"
            package(classes, BUILD, work / name)
            (work / name).replace(BUILD / name)
            if args.target == "test":
                subprocess.run(
                    [
                        args.java,
                        "-jar",
                        tool("ecj.jar"),
                        "-25",
                        "-proc:none",
                        "-cp",
                        classes,
                        "-d",
                        classes,
                        ROOT / "tests/ScreenTest.java",
                        ROOT / "tests/CatalogTest.java",
                    ],
                    check=True,
                )
                subprocess.run(
                    [args.java, "-cp", classes, "dev.fieldnotes.ScreenTest"], check=True
                )
                subprocess.run(
                    [args.java, "-cp", os.pathsep.join(map(str, (classes, BUILD / name, client))),
                     "dev.fieldnotes.CatalogTest"], check=True
                )
                subprocess.run(
                    [sys.executable, "-m", "unittest", "discover", "-s", "tests"],
                    cwd=ROOT,
                    check=True,
                )
    print("Built in", BUILD)


if __name__ == "__main__":
    main()
