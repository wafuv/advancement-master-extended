"""Shared client resources for disposable test instances."""
from concurrent.futures import ThreadPoolExecutor
import json
from client import VERSION, install, download


def prepare(root):
    install(root)
    client = root / "versions" / VERSION / f"{VERSION}.jar"
    version = json.loads(client.with_suffix(".json").read_bytes())
    index = version["assetIndex"]
    download(root / "assets" / "indexes" / (version["assets"] + ".json"), index["url"], index["sha1"])
    # The client needs the external fonts, icons and resource packs even in a virtual display.
    objects = json.loads((root / "assets" / "indexes" / (version["assets"] + ".json")).read_bytes())["objects"]
    hashes = {obj["hash"] for name, obj in objects.items()
              if not name.endswith(".ogg") and "/lang/" not in name}
    with ThreadPoolExecutor(10) as pool:
        jobs = [pool.submit(download, root / "assets" / "objects" / h[:2] / h,
                            f"https://resources.download.minecraft.net/{h[:2]}/{h}", h) for h in hashes]
        for job in jobs:
            job.result()
    cp = [client]
    for lib in version["libraries"]:
        a = lib["downloads"].get("artifact")
        if not a or ("natives-" in a["path"] and not a["path"].endswith("natives-linux.jar")):
            continue
        path = root / "libraries" / a["path"]
        if not path.exists():
            download(path, a["url"], a["sha1"])
        cp.append(path)
    return cp, version
