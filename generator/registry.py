import collections
import json
from .origins import resource_order
from .origins import asset, z

item_registry = {}
block_registry = {}
for l in asset("registry.txt").read_text(encoding="utf8").splitlines():
    t, k, *r = l.split("|")
    (item_registry if t == "I" else block_registry)[k] = r
recipes = collections.defaultdict(list)
for n in resource_order:
    if "/recipe/" not in n or not n.endswith(".json"):
        continue
    v = json.loads(z.read(n))
    k = n.split("/")[-1][:-5]
    if v["type"].startswith("minecraft:craft"):
        recipes[
            v.get("result", {})
            .get("id", "filled_map" if k.startswith("map_") else "repair_item")
            .split(":")[-1]
        ].append(k)
