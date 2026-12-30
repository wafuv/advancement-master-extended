"""Run a test-only Fabric driver in a disposable singleplayer world."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import urllib.request
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from client import VERSION, download
from runtime import prepare

mod = sys.argv[1] == "mod"
root = Path("run").resolve()
mods = root / "mods"
mods.mkdir()
cp, version = prepare(root)
url = f"https://meta.fabricmc.net/v2/versions/loader/{VERSION}/0.20.1/profile/json"
profile = json.load(urllib.request.urlopen(url, timeout=60))
for lib in profile["libraries"]:
    group, name, ver = lib["name"].split(":")
    rel = f"{group.replace('.', '/')}/{name}/{ver}/{name}-{ver}.jar"
    path = root / "libraries" / rel
    download(path, lib["url"] + rel, lib.get("sha1", "7c7f9831e9f27b303d5d08decb5f4258a9f03296"))
    cp.insert(0, path)

jar = next(Path("dist").glob("*.jar")).resolve()
if mod:
    shutil.copy(jar, mods)
else:
    shutil.copy(next(Path("dist").glob("*.zip")), root / "pack.zip")
classes = root / "classes"
sources = [Path(__file__).with_name(n) for n in ("Probe.java", "ModCheck.java")]
mixins = ["Probe"]
if not mod:
    # Register the standalone ZIP before world creation without loading the release mod.
    packs = Path("src/main/java/dev/fieldnotes/mixin/Packs.java").read_text()
    packs = packs.replace("package dev.fieldnotes.mixin;", "package smoke;")
    packs = packs.replace("dev.fieldnotes.Rules.path()", 'java.nio.file.Path.of("pack.zip")')
    (root / "Packs.java").write_text(packs)
    sources.append(root / "Packs.java")
    mixins.append("Packs")
subprocess.run(["javac", "-proc:none", "-cp", os.pathsep.join(map(str, cp + [jar])),
                "-d", classes, *sources], check=True)
with ZipFile(mods / "driver.jar", "w") as driver:
    for path in classes.rglob("*.class"):
        driver.write(path, path.relative_to(classes))
    driver.writestr("fabric.mod.json", json.dumps(dict(
        schemaVersion=1, id="smoke", version="1.0.0", mixins=["smoke.json"])))
    driver.writestr("smoke.json", json.dumps(dict(
        required=True, package="smoke", client=mixins, compatibilityLevel="JAVA_25")))
(root / "options.txt").write_text("onboardAccessibility:false\nrenderDistance:4\nsimulationDistance:5\n")
cmd = ["java", "-Xmx4800m", "-XX:ActiveProcessorCount=2", "-DtestMod=" + str(mod).lower(),
       "-cp", os.pathsep.join(map(str, cp)), profile["mainClass"], "--version", VERSION,
       "--gameDir", str(root), "--assetsDir", str(root / "assets"), "--assetIndex", version["assets"],
       "--username", "SmokeTest", "--accessToken", "0", "--width", "854", "--height", "480"]
record = os.getenv("RECORD") == "1"
capture = None
if record:
    cmd[-3], cmd[-1] = "1440", "1120"
    cmd.insert(1, "-Drecord=true")
    with (root / "options.txt").open("a") as out:
        out.write("guiScale:2\nchatVisibility:2\ntutorialStep:none\n")
with subprocess.Popen(cmd, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                      text=True, errors="replace") as proc:
    counts = []
    completed = False
    for line in proc.stdout:
        if record and capture is None and "PROBE screen game" in line:
            capture = subprocess.Popen(["ffmpeg", "-v", "error", "-f", "x11grab", "-draw_mouse", "0",
                "-video_size", "1440x1120", "-framerate", "30", "-i", os.environ["DISPLAY"],
                "-c:v", "libx264", "-threads", "2", "-preset", "ultrafast", "-crf", "16",
                "-pix_fmt", "yuv420p", "footage.mp4"], stdin=subprocess.PIPE)
        if "PROBE apple station count" in line:
            counts.append(int(line.split("count ")[1].split()[0]))
        if "PROBE completed" in line:
            completed = True
        if "Failed to create backend OpenGL" in line or "PROBE screen" in line and "ErrorScreen" in line:
            print(line[:350])
            proc.kill()
        if "PROBE" in line or "ERROR" in line or "Exception" in line or "Loaded " in line:
            print(line[:350].rstrip())
    if capture:
        capture.communicate(b"q")
    if proc.wait() or not completed or counts != [0, 1, 1]:
        raise SystemExit("Minecraft test failed")
