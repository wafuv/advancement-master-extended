"""Serialize both editions from the same survival catalog. Run through build.py."""

import json
import sys
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from . import catalog
from .extensions import EXTRA
from .origins import advancements, asset, z
from .registry import item_registry
from .milestones import resources, functions


def write(archive, name, value):
    info = ZipInfo(name)
    info.compress_type = ZIP_DEFLATED
    info.create_system = 3
    info.external_attr = 0o100644 << 16
    if not isinstance(value, str):
        value = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    archive.writestr(info, value)


def mod_entry(key, rules, overrides):
    if key not in overrides:
        return rules
    change = overrides[key]
    result = {**rules, "display": {**rules["display"], **change["display"]}}
    if "parent" in change:
        result.pop("parent", None)
    return result


def write_index(out, overrides):
    # Row number is the saved catalog ID. Never derive it from dict insertion order.
    seen = set()
    with (out / "notes.tsv").open("w", encoding="utf8", newline="\n") as stream:
        families = asset("families.tsv").read_text(encoding="utf8").splitlines(True)
        stream.writelines(families[:117])
        for (_, tab, _), (key, goal, _, _) in zip(EXTRA, catalog.missions[40:], strict=True):
            stream.write(f"{goal}\t{catalog.station_label(key)}\t{tab}\n")
        stream.writelines(families[117:])
        with asset("order.tsv").open(encoding="utf8") as rows:
            for row in rows:
                category, group, key = row.rstrip("\n").split("\t")
                if key in seen:
                    raise ValueError(f"Duplicate catalog ID {key}")
                seen.add(key)
                display = mod_entry(key, advancements[key], overrides)["display"]
                fields = [
                    category,
                    group,
                    key,
                    display["title"],
                    display["description"],
                    display["frame"],
                    display["icon"]["id"].removeprefix("minecraft:"),
                    advancements[key].get("parent", "").removeprefix("fieldnotes:"),
                ]
                if any("\t" in field or "\n" in field for field in fields):
                    raise ValueError(f"Invalid text in {key}")
                stream.write("\t".join(fields) + "\n")
    if seen != {k for k, v in advancements.items() if "display" in v}:
        raise ValueError("Catalog order does not cover the displayed advancements")


def generate(out):
    overrides = dict(
        json.loads(line)
        for line in asset("display.jsonl").read_text(encoding="utf8").splitlines()
    )
    if overrides.keys() - advancements.keys():
        raise ValueError("Unknown display override")
    write_index(out, overrides)
    vanilla = set(z.namelist())
    with (
        ZipFile(out / "300-Million-Advancements-Datapack-26.4.1.zip", "w") as standalone,
        ZipFile(out / "fieldnotes.rules", "w") as bundled,
    ):
        root = Path(__file__).resolve().parents[1]
        for archive in [standalone, bundled]:
            for name in ("LICENSE", "NOTICE.txt"):
                write(archive, name, (root / name).read_text(encoding="utf8"))
            write(
                archive,
                "pack.mcmeta",
                {
                    "pack": {
                        "min_format": [129, 0],
                        "max_format": [129, 0],
                        "description": "300 Million Advancements Data Pack • Java 26.4.1",
                    }
                },
            )
        for key, rules in advancements.items():
            if (
                "display" in rules
                and rules["display"]["icon"]["id"][10:] not in item_registry
            ):
                raise ValueError(key)
            parent = rules.get("parent")
            if parent and not (
                parent.removeprefix("fieldnotes:") in advancements
                or "data/minecraft/advancement/" + parent[10:] + ".json" in vanilla
            ):
                raise ValueError(parent)
            path = f"data/fieldnotes/advancement/{key}.json"
            write(standalone, path, rules)
            write(bundled, path, mod_entry(key, rules, overrides))
        for archive in [standalone, bundled]:
            for key, value in resources.items():
                write(archive, "data/fieldnotes/" + key + ".json", value)
            for key, commands in functions.items():
                if archive is bundled and key.startswith(("seven/win/", "eight/win/")):
                    if key.startswith("eight/") and int(key.split("/")[-1]) > 140:
                        # The mod displays its own notification. No legacy milestones here.
                        commands = "# Handled by the client"
                    else:
                        commands = asset(
                            "messages/" + key.rsplit("/", 1)[1] + ".mcfunction"
                        ).read_text(encoding="utf8")
                write(
                    archive, "data/fieldnotes/function/" + key + ".mcfunction", commands
                )
            for key in ("load", "tick"):
                write(
                    archive,
                    "data/minecraft/tags/function/" + key + ".json",
                    {"values": ["fieldnotes:" + key]},
                )
    print(
        f"{len(advancements):,} records, {len(functions):,} functions, 300,384,000 unlocks"
    )


if __name__ == "__main__":
    generate(Path(sys.argv[1]))
