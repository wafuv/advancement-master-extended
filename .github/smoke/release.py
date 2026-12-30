"""Exercise the release with an unmodified client and X11 input in a temporary game directory."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess as sp
import sys
import time
import urllib.request
import minecraft_launcher_lib as launcher
import nbtlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from client import VERSION, download
from runtime import prepare

edition = sys.argv[1]
root = Path("run").resolve()
vanilla = edition == "vanilla"
asset = "Datapack-26.4.1.zip" if vanilla else "Mod-26.4.1.jar"
file = root / ("300-Million-Advancements-" + asset)
release = "https://github.com/wafuv/advancement-master-extended/releases/download/v1.21.0-extended.1/"
sp.run(["curl", "-fsSL", "--retry", "3", release + file.name, "-o", file], check=True)
expected = ("f9f55038bea29cf0bec125753f207a9c6a1a1e0bdde2cd133c939af5155a4f07" if vanilla else
            "c243ee96e4a59b943e9d4f2519b6cadb46f9093430e0c79e2031726b4a52a23a")
assert hashlib.sha256(file.read_bytes()).hexdigest() == expected
print("Verified", file.name, expected)
cp, version = prepare(root)
profile = VERSION
if not vanilla:
    base, ver, digest = {
        "forge": ("https://maven.minecraftforge.net/net/minecraftforge/forge",
                  "26.4.1-68.0.4", "3541983ff61d10be5cb4c87fcb68693f90ba50f2"),
        "neoforge": ("https://maven.neoforged.net/releases/net/neoforged/neoforge",
                     "26.4.1.7-beta", "228594e2f58f530571743ae8e07c8d8fbd3c2cd8"),
    }[edition]
    sp.run(["curl", "-fsSL", "--retry", "3", f"{base}/{ver}/{edition}-{ver}-installer.jar",
            "-o", root / "installer.jar"], check=True)
    assert hashlib.sha1((root / "installer.jar").read_bytes()).hexdigest() == digest
    (root / "launcher_profiles.json").write_text('{"profiles":{}}')
    with (root / "output.log").open("w") as log:
        sp.run(["java", "-Djava.awt.headless=true", "-jar", "installer.jar", "--installClient", str(root)],
               stdout=log, stderr=sp.STDOUT, cwd=root, check=True, timeout=330)
    profile = next(p.name for p in (root / "versions").iterdir() if p.name != VERSION)
    print("Installed", profile)
    (root / "mods").mkdir(exist_ok=True)
    shutil.copy(file, root / "mods")
else:
    assert not (root / "mods").exists()
options = dict(username="SmokeTest", uuid="00000000000000000000000000000001", token="0",
               executablePath="java", jvmArguments=["-Xmx6500m", "-XX:ActiveProcessorCount=3"])
(root / "options.txt").write_text("onboardAccessibility:false\nrenderDistance:3\nsimulationDistance:5\nguiScale:2\npauseOnLostFocus:false\n")
cmd = launcher.command.get_minecraft_command(profile, str(root), options)
cmd.extend(["--width", "1080", "--height", "800"])
if vanilla:
    assert "net.minecraft.client.main.Main" in cmd
    assert not any("fabric" in v.lower() for v in cmd)
print("Launching", profile)

def start(extra):
    with (root / "output.log").open("w") as log:
        return sp.Popen(cmd + extra, stdout=log, stderr=sp.STDOUT, cwd=root)

def x(*args):
    return sp.check_output(["xdotool", *map(str, args)], text=True).strip()

def snap(name):
    sp.run(["import", "-window", "root", "-crop", "1080x800+0+0", "+repage",
            "-quality", "92", f"captures/{name}.jpg"], check=True)

def wait_for(needle, seconds):
    end = time.time() + seconds
    while time.time() < end:
        if proc.poll() is not None:
            raise RuntimeError(f"Exited {proc.returncode} before {needle}")
        lines = (root / "output.log").read_text(errors="replace").splitlines()
        for line in reversed(lines):
            if needle in line:
                print(line[:200])
                return
        time.sleep(1)
    snap("timeout")
    raise TimeoutError(needle)

def key(k):
    x("key", k)
    time.sleep(.5)

def command(text):
    key("slash")
    x("type", "--delay", "32", text)
    key("Return")
    time.sleep(.6)

proc = start([])
wait_for("Created: ", 85)
time.sleep(12)
snap("01-title")
x("mousemove", 540, 310)
time.sleep(.6)
x("click", 1)
time.sleep(42 if not vanilla else 12)
snap("02-create")
key("Return")
wait_for("joined the game", 65)
time.sleep(9)
snap("03-spawn")
if not vanilla:
    key("l")
    time.sleep(8)
    snap("04-atlas")
    key("Escape")


def close_world():
    key("Escape")
    time.sleep(3)
    proc.terminate()
    proc.wait(timeout=45)


close_world()
world = next((root / "saves").glob("*/level.dat")).parent
if vanilla:
    packs = world / "datapacks"
    packs.mkdir(exist_ok=True)
    shutil.copy(file, packs)
# Enable commands only in this disposable world to set up a deterministic station.
data = nbtlib.load(world / "level.dat")
data["Data"]["allowCommands"] = nbtlib.Byte(1)
data.save()


def reopen():
    global proc
    proc = start(["--quickPlaySingleplayer", world.name])
    wait_for("joined the game", 190)
    time.sleep(10)


def check_score(n, name):
    command("trigger fnnotes set 261")
    time.sleep(2)
    snap(name)
    wait_for(f"Eat Apple  {n} / 992,000", 6)


reopen()
command("datapack list enabled")
check_score(0, "05-query")
for line in ["gamemode survival", "tp @s ~ ~ ~ 0 -45", "setblock ~ ~-1 ~ stone",
             "setblock ~1 ~ ~ crafting_table", "item replace entity @s weapon.offhand with diamond",
             "item replace entity @s weapon.mainhand with apple 2", "effect give @s hunger 4 120 true"]:
    command(line)
time.sleep(5)
for i in [1, 2]:
    x("mousedown", 3)
    time.sleep(2.2)
    x("mouseup", 3)
    time.sleep(1)
    check_score(1, f"06-bite-{i}")
close_world()
reopen()
check_score(1, "07-restored")
close_world()
print("PASS", edition, "first unlock, repeat and world reload")
