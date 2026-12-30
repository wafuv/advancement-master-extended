from itertools import combinations
import json
from .inventory import tick_checks
from .origins import player, trig, z
from .interactions import icon
from .milestones import resources, functions, adv, field, hus, neat, pred, stat, tier
from .activities import biomes, rank
from .inventory import (
    add_challenge,
    award,
    cond,
    get,
    number,
    objective,
    obs,
    op,
    second_checks,
    interval_checks,
    st,
)


def vanilla(k):
    return json.loads(z.read("data/minecraft/advancement/" + k + ".json"))["criteria"]


def files(k):
    return sorted(
        x.split("/")[-1][:-5]
        for x in z.namelist()
        if x.startswith("data/minecraft/" + k + "/") and x.endswith(".json")
    )


def loc(**kw):
    return trig("location", player=player({"minecraft:location": kw}))


def funny(k, t, d, i="paper", c=None, f="task"):
    add_challenge("silly/" + k, t, d, i, f, c, par=adv)


def fc(k, t, d, q, i="paper", into=interval_checks):
    funny(k, t, d, i)
    into.append(award(q, "silly/" + k))


funny(
    "channel",
    "Changing the Channel",
    "Switch selected hotbar slots. Same ads, different channel.",
    "compass",
)
fc(
    "left",
    "Left-Handed Compliment",
    "Hold a flower in your offhand. This one is for you.",
    "if items entity @s weapon.offhand #minecraft:flowers",
    "poppy",
    tick_checks,
)
objective("oldselect lastchange clock6")
idx = next(i for i, line in enumerate(tick_checks) if line == op("lastsel", "sel"))
funny(
    "other",
    "The Other Left",
    "Switch straight back to your previous hotbar slot. Reconsideration is free.",
    "compass",
)
tick_checks[idx:idx] = [
    award(
        "unless score @s fn.sel = @s fn.lastsel if score @s fn.sel = @s fn.oldselect",
        "silly/other",
    ),
    "execute unless score @s fn.sel = @s fn.lastsel run " + op("oldselect", "lastsel"),
]
for k, q, lo, hi, unit, ic in [
    ("air", "Air", 0, 300, "air ticks", "water_bucket"),
    ("frost", "TicksFrozen", 0, 140, "frozen ticks", "powder_snow_bucket"),
    ("fire", "Fire", 1, 300, "fire ticks remaining", "blaze_powder"),
    ("abs", "AbsorptionAmount", 0, 16, "absorption points", "golden_apple"),
    ("sat", "foodSaturationLevel", 0, 20, "saturation points", "bread"),
    (
        "exh",
        "foodExhaustionLevel",
        0,
        40,
        "tenths of an exhaustion point",
        "rabbit_foot",
    ),
    ("progress", "XpP", 0, 99, "percent of an XP bar", "experience_bottle"),
]:
    scale = {"exh": 10, "progress": 100}.get(k, 1)
    for i in range(lo, hi + 1):
        subject = str(i) + " " + unit
        ex = "air/" + str(i // 30) if k == "air" and i % 30 == 0 else None
        add_challenge(
            "meter/" + k + "/" + str(i),
            "" if ex else subject,
            "Have " + subject + " (rounded down).",
            ic,
            "goal" if k == "air" and i < 10 or k == "frost" and i >= 135 else "task",
            cat="meter",
            exact=ex,
            par=hus,
        )
    obs(
        k,
        "data get entity @s " + q + " " + str(scale),
        "meter/" + k,
        lo,
        hi,
        tick_checks,
    )
objective("oxygen burned")
tick_checks += [
    "execute if score @s fn.air matches ..0 run scoreboard players set @s fn.oxygen 1",
    "execute if score @s fn.fire matches 1.. run scoreboard players set @s fn.burned 1",
]
fc(
    "breath",
    "Manual Breathing",
    "Use at least one bubble of your air supply underwater.",
    "if score @s fn.air matches ..270 anchored eyes positioned ^ ^ ^ if block ~ ~ ~ water",
    "kelp",
    tick_checks,
)
fc(
    "recover",
    "Automatic Breathing",
    "Recover to full air after running out.",
    "if score @s fn.air matches 300 if score @s fn.oxygen matches 1",
    "glass_bottle",
    tick_checks,
)
fc(
    "room",
    "Room Temperature",
    "Stop burning after catching fire.",
    "if score @s fn.fire matches ..0 if score @s fn.burned matches 1",
    "campfire",
    tick_checks,
)
objective("eyes oldair")
tick_checks += [
    "execute store success score @s fn.eyes run execute anchored eyes positioned ^ ^ ^ if block ~ ~ ~ water"
]
fc(
    "fresh",
    "A Breath of Fresh Air",
    "Move your eyes out of water with half a heart and less than a full air bar.",
    "if score @s fn.eyes matches 0 if score @s fn.oldair matches 1 if score @s fn.air matches ..299 if entity @s[nbt={Health:1.0f}]",
    "heart_of_the_sea",
    tick_checks,
)
tick_checks.append(op("oldair", "eyes"))
fc(
    "shallow",
    "Waterboarding Yourself",
    "Run out of air with your eyes in water and air one block above your eyes.",
    "if score @s fn.air matches ..0 if score @s fn.eyes matches 1 anchored eyes positioned ^ ^ ^ if block ~ ~1 ~ air",
    "water_bucket",
    tick_checks,
)
effects = sorted(
    k.split(":")[1]
    for k in vanilla("nether/all_effects")["all_effects"]["conditions"]["effects"]
)


def eff(x, **kw):
    return trig("effects_changed", effects={"minecraft:" + x: kw})


for x in effects:
    ic = "potion"
    add_challenge(
        "effect/" + x,
        "",
        "Have " + neat(x) + ".",
        ic,
        rank(x),
        eff(x),
        exact="effect/" + x,
        par="minecraft:nether/brew_potion",
    )
    for level in range(
        1,
        1
        + {
            "bad_omen": 5,
            "hero_of_the_village": 5,
            "trial_omen": 5,
            "raid_omen": 5,
            "absorption": 4,
            "mining_fatigue": 3,
            "resistance": 4,
            "slowness": 6,
            "regeneration": 2,
            "speed": 2,
            "haste": 2,
            "poison": 2,
            "wither": 2,
            "jump_boost": 2,
            "strength": 2,
            "hunger": 1,
        }.get(x, 1),
    ):
        if x == "slowness" and level in (2, 3, 5):
            continue
        if x in ["trial_omen", "raid_omen"] and level > 1:
            continue
        add_challenge(
            f"power/{x}/{level}",
            neat(x) + " " + str(level),
            f"Have {neat(x)} at effect level {level}.",
            ic,
            tier(level, 2, 4),
            eff(x, amplifier=level - 1),
            cat="ailment",
            par=field("effect/" + x),
        )
    for dur in (1, 3, 5, 10, 20, 30, 60, 120, 180, 240, 360, 480):
        if dur > {
            "bad_omen": 480,
            "trial_omen": 480,
            "raid_omen": 30,
            "hero_of_the_village": 480,
            "absorption": 120,
            "darkness": 15,
            "blindness": 20,
            "nausea": 15,
            "levitation": 10,
            "dolphins_grace": 5,
            "breath_of_the_nautilus": 10,
            "conduit_power": 13,
            "wither": 40,
            "hunger": 10,
            "glowing": 10,
            "infested": 180,
            "weaving": 180,
            "oozing": 180,
            "wind_charged": 180,
            "regeneration": 120,
            "resistance": 300,
            "poison": 90,
            "jump_boost": 480,
            "haste": 17,
            "mining_fatigue": 300,
            "strength": 480,
            "slowness": 240,
        }.get(x, 480):
            continue
        # Exact duration at the sampled tick. A native predicate is evaluated only while the effect is present.
        pth = f"timer/{x}/{dur}"
        add_challenge(
            pth,
            neat(x) + " " + str(dur) + "s",
            f"Have {dur} whole seconds remaining on {neat(x)} (rounded up).",
            ic,
            rank(x),
            cat="ailment",
            par=field("effect/" + x),
        )
        resources["predicate/" + pth] = player(
            {
                "minecraft:effects": {
                    "minecraft:" + x: {
                        "duration": {"min": 20 * dur - 19, "max": 20 * dur}
                    }
                }
            }
        )
        interval_checks.append(award("if predicate fieldnotes:" + pth, pth))
for x, y in combinations(effects, 2):
    if x == "bad_omen" and y in ["raid_omen", "trial_omen"]:
        continue
    add_challenge(
        "pairfx/" + x + "/" + y,
        neat(x) + " + " + neat(y),
        "Have " + neat(x) + " and " + neat(y) + " simultaneously.",
        "potion",
        "goal",
        trig("effects_changed", effects={x: {}, y: {}}),
        cat="ailment",
        par="minecraft:nether/brew_potion",
    )
for n in range(1, 31):
    add_challenge(
        "effects/" + str(n),
        str(n) + " Effects",
        f"Have exactly {n} active effects simultaneously.",
        "dragon_breath",
        tier(n, 4, 10),
        cat="ailment",
        par=adv,
    )
obs("effects", "data get entity @s active_effects", "effects", 1, 30, tick_checks)
# Angles are read as signed degrees. Rotate the yaw into [0,359] with scoreboard modulo.
objective("yaw lastyaw pitch lastpitch turn oldangle diff")
functions["load"] += st("yaw", 360).replace("@s", "#circle") + "\n"
for axis, lo, hi in [("yaw", 0, 359), ("pitch", -90, 90)]:
    for a in range(lo, hi + 1):
        add_challenge(
            f"{axis}/{a}",
            axis.title() + " " + str(a) + "°",
            f"Face a {axis} of {a} degrees rounded down"
            + (" modulo 360." if axis == "yaw" else "."),
            "compass",
            "task",
            cat="direction",
            par=adv,
        )
    tick_checks.append(
        get(axis, "data get entity @s Rotation[" + str(int(axis == "pitch")) + "] 1")
    )
    if axis == "yaw":
        tick_checks.append("scoreboard players operation @s fn.yaw %= #circle fn.yaw")
    tick_checks.append(
        "execute unless score @s fn."
        + axis
        + " = @s fn.last"
        + axis
        + " run "
        + number(axis, axis)
    )
    if axis == "pitch":
        tick_checks.append(op("lastpitch", axis))
for i, k in enumerate(
    "south southwest west northwest north northeast east southeast".split()
):
    add_challenge(
        "facing/" + k,
        neat(k),
        "Face " + k + " within one eighth of a turn.",
        "compass",
        cat="direction",
        par=adv,
    )
    if i == 0:
        tick_checks.append(award(cond("yaw", "338..359"), "facing/south"))
    tick_checks.append(
        award(
            cond("yaw", str(max(0, i * 45 - 22)) + ".." + str(i * 45 + 22)),
            "facing/" + k,
        )
    )
tick_checks += [
    op("diff", "yaw"),
    "execute unless score @s fn.lastyaw matches 0..359 run " + op("lastyaw", "yaw"),
    "scoreboard players operation @s fn.diff -= @s fn.lastyaw",
    "execute if score @s fn.diff matches 181.. run scoreboard players remove @s fn.diff 360",
    "execute if score @s fn.diff matches ..-181 run scoreboard players add @s fn.diff 360",
    "scoreboard players operation @s fn.turn += @s fn.diff",
    op("lastyaw", "yaw"),
]
fc(
    "globe",
    "The Earth Is Round",
    "Accumulate 360 degrees of net yaw in either direction, measured in whole degrees per tick.",
    cond("turn", "360.."),
    "compass",
    tick_checks,
)
tick_checks.append(award(cond("turn", "..-360"), "silly/globe"))
objective("left")
for k in ["forward", "backward", "left", "right", "jump", "sneak", "sprint"]:
    pred("input/" + k, {"minecraft:type_specific/player": {"input": {k: True}}})
    add_challenge(
        "input/" + k,
        neat(k),
        "Send the " + k + " movement input.",
        "leather_boots",
        cat="direction",
        par=adv,
    )
    tick_checks.append(award("if predicate fieldnotes:input/" + k, "input/" + k))
fc(
    "politics",
    "Getting Political",
    "Press the left movement key.",
    "if predicate fieldnotes:input/left",
    "red_wool",
    tick_checks,
)
fc(
    "bipartisan",
    "Bipartisan Support",
    "Press right within a second of pressing left.",
    "if score @s fn.left matches 1.. if predicate fieldnotes:input/right",
    "blue_wool",
    tick_checks,
)
tick_checks += [
    "execute if score @s fn.left matches 1.. run scoreboard players remove @s fn.left 1",
    "execute if predicate fieldnotes:input/left run " + st("left", 20),
]
for n in range(16):
    add_challenge(
        "light/" + str(n),
        "",
        f"Stand at light level {n}.",
        "torch",
        c=loc(light={"light": n}),
        exact="light/" + str(n),
        par=adv,
    )


def clock(k, a, b, period=24000):
    resources["predicate/" + k] = {
        "type": "minecraft:time_check",
        "clock": "minecraft:overworld",
        "period": period,
        "value": {"min": a, "max": b},
    }
    return "if predicate fieldnotes:" + k


for i in range(24):
    k = "hour/" + str(i)
    a = ((i - 6) % 24) * 1000
    add_challenge(
        k, "", f"Be in the Overworld during hour {i:02d}:00.", "clock", exact=k, par=adv
    )
    second_checks.append(
        award("if dimension minecraft:overworld " + clock(k, a, a + 999), k)
    )
for i, x in enumerate(
    [
        "Full Moon",
        "Waning Gibbous",
        "Last Quarter",
        "Waning Crescent",
        "New Moon",
        "Waxing Crescent",
        "First Quarter",
        "Waxing Gibbous",
    ]
):
    k = "moon/" + str(i)
    add_challenge(
        k,
        x,
        "Spend part of the night in the Overworld during a " + x + ".",
        "clock",
        cat="time",
        par=adv,
    )
    second_checks.append(
        award(
            "if dimension minecraft:overworld "
            + clock(k, i * 24000 + 13000, i * 24000 + 22999, 192000),
            k,
        )
    )
clock("daylight", 0, 11999)
clock("darktime", 13000, 22999)
for n in range(1, 1001):
    add_challenge(
        "days/" + str(n),
        "Day " + str(n),
        f"Go {n} full Minecraft days of play time without dying.",
        "clock",
        tier(n, 10, 100),
        stat("time_since_death", 24000 * n),
        cat="time",
        par=adv,
    )
for x in files("worldgen/structure"):
    add_challenge(
        "structure/" + x,
        neat(x),
        "Enter the bounds of " + neat(x) + ".",
        "map",
        rank(x),
        loc(structures="minecraft:" + x),
        cat="map",
        par=adv,
    )
for mode, checks in [
    ("clear", {"raining": False}),
    ("rain", {"raining": True, "thundering": False}),
    ("thunder", {"thundering": True}),
]:
    resources["predicate/state/" + mode] = {"type": "minecraft:weather_check", **checks}
for x in biomes:
    if (
        x
        in "nether_wastes warped_forest soul_sand_valley basalt_deltas crimson_forest the_end end_highlands small_end_islands end_midlands end_barrens".split()
    ):
        continue
    for mode in ["daylight", "darktime", "clear", "rain", "thunder"]:
        k = "climate/" + mode + "/" + x
        test = resources[
            "predicate/"
            + ("state/" if mode in ["rain", "clear", "thunder"] else "")
            + mode
        ]
        phrase = {
            "daylight": "in daytime",
            "darktime": "at night",
            "clear": "during clear weather",
            "rain": "while the world has rain weather",
            "thunder": "during a global thunderstorm",
        }[mode]
        add_challenge(
            k,
            neat(mode) + " " + neat(x),
            "Visit " + neat(x) + " " + phrase + ".",
            "clock",
            "goal" if mode == "thunder" else "task",
            trig(
                "location",
                player={
                    "type": "minecraft:all_of",
                    "terms": [
                        player({"minecraft:location": {"biomes": "minecraft:" + x}}),
                        test,
                    ],
                },
            ),
            cat="sky",
            par=adv,
        )
for x in range(1, 11):
    pth = "depth/" + str(x)
    add_challenge(
        pth,
        str(x) + " Blocks",
        f"Have water at your eyes and at each of {x} blocks directly above them.",
        "kelp",
        cat="swim",
        par=adv,
    )
    interval_checks.append(
        award(
            "anchored eyes positioned ^ ^ ^ "
            + " ".join(f"if block ~ ~{j} ~ water" for j in range(x + 1)),
            pth,
        )
    )
for liquid in ["water", "lava", "bubble_column", "powder_snow"]:
    add_challenge(
        "liquid/" + liquid,
        neat(liquid),
        "Enter " + neat(liquid) + ".",
        icon(liquid),
        c=trig("enter_block", block=liquid),
        cat="swim",
        par=adv,
    )
for drag, k in [("true", "down"), ("false", "up")]:
    add_challenge(
        "bubble/" + k,
        neat(k),
        "Enter a bubble column that pushes " + k + ".",
        "magma_block" if k == "down" else "soul_sand",
        c=trig("enter_block", block="bubble_column", state={"drag": drag}),
        cat="swim",
        par=adv,
    )
