"""Install only the compile inputs on the ephemeral GitHub Actions runner."""

import hashlib
import json
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

VERSION = "26.4.1"
MANIFEST = "9e644161ef390571bf01f72f722d6a428aedbbfd"


def download(path, url, sha1):
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=90) as response:
                data = response.read()
            if hashlib.sha1(data).hexdigest() != sha1:
                raise ValueError(f"Hash mismatch for {path.name}")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            return
        except OSError:
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)


def install(root):
    metadata = root / "versions" / VERSION / f"{VERSION}.json"
    download(metadata, f"https://piston-meta.mojang.com/v1/packages/{MANIFEST}/{VERSION}.json", MANIFEST)
    version = json.loads(metadata.read_bytes())
    inputs = [(metadata.with_suffix(".jar"), version["downloads"]["client"])]
    for lib in version["libraries"]:
        artifact = lib["downloads"].get("artifact")
        if artifact and "natives-" not in artifact["path"]:
            inputs.append((root / "libraries" / artifact["path"], artifact))
    with ThreadPoolExecutor(6) as pool:
        jobs = [pool.submit(download, p, a["url"], a["sha1"]) for p, a in inputs]
        for job in jobs:
            job.result()


if __name__ == "__main__":
    install(Path(sys.argv[1]))
