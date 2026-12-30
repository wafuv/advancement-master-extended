import re
from .origins import advancements, asset, trig
from .registry import item_registry
from .interactions import h, icon, items, label
from .milestones import functions, bunch, copy, grant, join, neat, put, story
from .activities import info, rank, stats
from collections import defaultdict

lib = defaultdict(list)
for file in ["library.txt", "duracopy.txt"]:
    for row in asset(file).read_text(encoding="utf8").splitlines():
        a, b, c = row.split("|")
        lib[a].append((b, c))
# More stack goals and action variants.
for cat, base, n in [("full", story, 0), ("pair", story, 2)]:
    keys = [
        x
        for x in items
        if int(info[x][0]) > 1
        and "count/" + x + "/2" not in advancements
        and x not in ["dragon_egg", "silence_armor_trim_smithing_template_unused"]
    ]

    def qty(x):
        return n or int(info[x][0])

    bunch(
        cat,
        base,
        [
            (
                x,
                str(qty(x)) + " " + label(x),
                f"Carry a stack of exactly {qty(x)} × {label(x)}.",
                x,
                rank(x),
                trig("inventory_changed", items=[{"items": x, "count": qty(x)}]),
            )
            for x in keys
        ],
    )
for cat, n in [("mine", 64), ("picked_up", 64), ("dropped", 64)]:
    keys = [
        x.split("/")[1]
        for x in advancements
        if x.startswith(cat + "/")
        and (cat == "mine" or int(info[x.split("/")[1]][0]) == 64)
    ]
    keys = [
        x
        for x in keys
        if x
        not in [
            "dragon_egg",
            "reinforced_deepslate",
            "spawner",
            "vault",
            "trial_spawner",
        ]
    ]
    verb = {"mine": "Mine", "picked_up": "Pick up", "dropped": "Drop"}[cat]
    bunch(
        "sixtyfour/" + cat,
        story,
        [
            (
                x,
                label(x) + " ×64",
                verb + " 64 × " + label(x) + " over time.",
                icon(x),
                "challenge" if rank(x) != "task" else "goal",
                stats("mined" if cat == "mine" else cat, x, n),
            )
            for x in keys
        ],
    )
for n in range(81000, len(advancements), 1000):
    put(
        "meta/n" + str(n),
        join,
        "Counting Toasts " + str(n),
        f"Earn {n:,} Advancement Master advancements excluding counting milestones.",
        "enchanted_book",
        "challenge",
    )
    functions["meta"] += (
        f"execute if score @s fn.total matches {n}.. unless entity @s[advancements={{fieldnotes:meta/n{n}=true}}] run "
        + grant("meta/n" + str(n))
        + "\n"
    )
titles = set()
descs = set()
matched = 0
kept = {
    "classic",
    "joke",
    "boat",
    "glass",
    "extras",
    "actions",
    "everyday",
    "attendance",
}


def pair_for(cat, k):
    pool = lib.get(cat) or lib["generic"]
    return pool[h(k, len(pool))]


for k, v in advancements.items():
    if not k.startswith("meta/"):
        v["rewards"] = {"function": "fieldnotes:count"}
    c, x = k.split("/", 1)
    d = v["display"]
    t = d["title"]
    desc = d["description"]
    if k in lib:
        t, line = lib[k][0]
        if c in ("health", "armor", "hunger", "xp", "slots"):
            line = line.partition(". ")[2] or line
        desc = (
            desc.split(". ")[0].rstrip(".") + ". " + line
            if c not in ("health", "hunger", "xp", "armor")
            else re.split(r"\. ", desc)[0].rstrip(".") + ". " + line
        )
        matched += 1
    elif c == "wear":
        item, num = x.split("/")
        left = int(num)
        mx = int(item_registry[item][1])
        pct = max(1, round(left * 100 / mx)) if left else 0
        a, b = lib["pct/" + str(pct)][0]
        t = a + " • " + label(item) + " " + num
        desc += " " + b
    elif c not in kept and t not in {v[0] for v in copy.values()}:
        cat = {
            "make": "craft",
            "recipe": "craft",
            "material": "craft",
            "hurt": "damage",
            "gear": "wear",
            "used": "use",
            "pair": "count",
            "full": "count",
            "move": "milestone",
            "meta": "milestone",
            "xp": "milestone",
            "altitude": "travel",
            "biome": "travel",
            "watch": "look",
            "hit": "mob",
            "slots": "count",
        }.get(c, c)
        subject = t
        if c in ("make", "collect", "walk", "use", "gear", "used"):
            subject = label(x)
        if c in ("make", "collect", "walk"):
            desc = desc.partition(". ")[0].rstrip(".") + "."
        if c == "feet":
            cat, item = x.split("/")
            subject = label(item)
        if c == "sixtyfour":
            cat = x.split("/")[0]
        if c == "food":
            subject = label(x.split("/")[0]) + " (" + x.split("/")[1] + "/20)"
        if c == "death":
            subject = label(x)
        if c == "mix":
            subject = neat(x.split("/")[0]) + " #" + t.split("#")[-1]
            desc = desc.replace(
                "Craft " + label(d["icon"]["id"][10:]),
                "Use the " + neat(x.split("/")[0]) + " recipe",
            )
        if c == "meta":
            subject = x[1:] + " Toasts"
        if c == "xp":
            subject = "Level " + x
        a, b = pair_for(cat, k)
        t = a.replace("X", subject) if "X" in a else a + " • " + subject
        desc += " " + b
    if t.casefold() in titles:
        t += " • " + neat(c)
    if t.casefold() in titles:
        t += " " + neat(x.replace("/", " "))
    if desc.casefold() in descs:
        desc += " " + t + "."
    assert t.casefold() not in titles, k
    assert desc.casefold() not in descs, k
    d.update(title=t, description=desc)
    titles.add(t.casefold())
    descs.add(desc.casefold())
