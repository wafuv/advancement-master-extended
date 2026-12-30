import json, zipfile, re, os
from pathlib import Path


def asset(filename):
    return Path(__file__).with_name("data") / filename


z = zipfile.ZipFile(os.environ["VANILLA_DATA"])


# Preserve server ordering for recipe aliases and parent chains.
resource_order = asset("registry-order.txt").read_text().splitlines()


def vanilla(path):
    return json.loads(z.read("data/minecraft/advancement/" + path + ".json"))


def trig(t, **kw):
    return {"do": {"trigger": "minecraft:" + t, "conditions": kw}}


def inv(i, count=1):
    return trig("inventory_changed", items=[{"items": i, "count": {"min": count}}])


def ent(m):
    return {
        "type": "minecraft:entity_properties",
        "entity": "this",
        "predicate": {"minecraft:entity_type": "minecraft:" + m},
    }


advancements = {}


def add(k, parent, t, d, i, c, frame="task", bg="stone"):
    display = dict(
        title=t,
        description=d,
        icon=dict(id="minecraft:" + i),
        frame=frame,
        show_toast=True,
        announce_to_chat=True,
    )
    if type(c) == str:
        c = inv(c)
    v = {"display": display, "criteria": c}
    if parent:
        v["parent"] = "fieldnotes:" + parent
    else:
        display.update(background="minecraft:gui/advancements/backgrounds/" + bg)
    assert k not in advancements
    advancements[k] = v
    return k


def article(n):
    return ("an " if n[0].lower() in "aeiou" else "a ") + n


names = {
    x[0]: x[1:]
    for x in [
        l.split("|") for l in asset("names.txt").read_text(encoding="utf8").splitlines()
    ]
}
groups = [
    "cow sheep pig chicken rabbit mooshroom goat horse donkey mule llama",
    "cat wolf fox bee armadillo panda ocelot parrot camel polar_bear sniffer",
    "villager wandering_trader trader_llama iron_golem snow_golem copper_golem allay pillager vindicator evoker vex ravager",
    "frog tadpole turtle axolotl dolphin cod salmon tropical_fish pufferfish squid glow_squid",
    "bat spider cave_spider silverfish slime bogged witch creaking frostbite warden",
    "zombie skeleton creeper husk stray drowned parched phantom zombie_villager zombie_horse skeleton_horse camel_husk",
    "nautilus zombie_nautilus guardian elder_guardian enderman endermite shulker ender_dragon",
    "zombified_piglin piglin piglin_brute hoglin zoglin strider blaze magma_cube wither_skeleton ghast happy_ghast wither",
    "breeze sulfur_cube",
]
assert set(" ".join(groups).split()) == set(names)
rides = {}
for m, b in re.findall(
    r"PASSENGER (\w+) (\d) [\d.]+ true", asset("passengers.txt").read_text()
):
    rides.setdefault(m, int(b))
for m in ["skeleton_horse", "zombie_horse", "goat"]:
    rides.pop(m, None)
add(
    "glass/root",
    None,
    "I Spy",
    "Get a Spyglass. Try the local wildlife first.",
    "spyglass",
    "spyglass",
    bg="adventure",
)
add(
    "boat/root",
    None,
    "Two Tickets, Please",
    "Get a Boat. Let your passenger board first.",
    "oak_boat",
    "#minecraft:boats",
    bg="husbandry",
)
glass = {}
for j, g in enumerate(groups):
    a = "glass/root"
    b = "boat/root"
    for m in g.split():
        t, d, bt = names[m]
        n = m.replace("_", " ").title()
        obj = article(n) if m != "ender_dragon" else "the Ender Dragon"
        c = next(iter(vanilla("adventure/spyglass_at_parrot")["criteria"].values()))
        c["conditions"]["player"]["predicate"]["minecraft:type_specific/player"][
            "looking_at"
        ]["minecraft:entity_type"] = "minecraft:" + m
        glass[m] = c
        if m not in ["parrot", "ghast", "ender_dragon"]:
            a = add(
                "glass/" + m,
                a,
                t,
                "Look at "
                + obj
                + " through a Spyglass. "
                + d.rstrip(".")
                + ("." if d[-1] not in "?!" else ""),
                "spyglass",
                {"spot": c},
                "goal"
                if m in "elder_guardian warden wither ravager".split()
                else "task",
            )
        if m in rides:
            obj = article("baby " + n) if rides[m] else obj
            if m == "happy_ghast":
                obj = "a Ghastling"
            if m in ("slime", "magma_cube"):
                obj = "a small " + n
            c = vanilla("husbandry/ride_a_boat_with_a_goat")["criteria"]
            next(iter(c.values()))["conditions"]["player"]["predicate"][
                "minecraft:vehicle"
            ]["minecraft:passenger"]["minecraft:entity_type"] = "minecraft:" + m
            b = add(
                "boat/" + m,
                b,
                bt,
                "Board a Boat with " + obj + " already inside.",
                [
                    "oak",
                    "spruce",
                    "birch",
                    "jungle",
                    "acacia",
                    "dark_oak",
                    "mangrove",
                    "cherry",
                    "pale_oak",
                ][j]
                + "_boat",
                c,
                "goal" if rides[m] else "task",
            )
add(
    "glass/all",
    "glass/root",
    "I've Seen It All",
    "Spot all 89 Survival mobs through a Spyglass, including the three vanilla sightings.",
    "ender_eye",
    glass,
    "challenge",
)


def old(k, p, t, d, i, c=None, f="task"):
    key = "classic/" + k
    if isinstance(c, str) and c.startswith("@"):
        v = vanilla(c[1:])
        add(key, "classic/" + p, t, d, i, v["criteria"], f)
        if "requirements" in v:
            advancements[key]["requirements"] = v["requirements"]
    else:
        add(key, "classic/" + p if p else None, t, d, i, c or i, f)


def player(pred):
    return {"type": "minecraft:entity_properties", "entity": "this", "predicate": pred}


old(
    "inventory",
    None,
    "Taking Inventory",
    "Put something in your inventory. Everyone starts somewhere.",
    "chest",
    trig("inventory_changed", slots={"occupied": {"min": 1}}),
)
old(
    "wood",
    "inventory",
    "Getting Wood",
    "Pick up a log. Splinters optional.",
    "oak_log",
    "#minecraft:logs",
)
old(
    "bench",
    "wood",
    "Benchmarking",
    "Get a Crafting Table and make some room.",
    "crafting_table",
)
old(
    "mine",
    "bench",
    "Time to Mine!",
    "Get a Wooden Pickaxe. It has a short career ahead.",
    "wooden_pickaxe",
)
old("hot", "mine", "Hot Topic", "Get a Furnace. Things are heating up.", "furnace")
old("iron", "hot", "Acquire Hardware", "Pick up an Iron Ingot.", "iron_ingot")
old(
    "farm",
    "bench",
    "Time to Farm!",
    "Get a Wooden Hoe and put down roots.",
    "wooden_hoe",
)
old("bread", "farm", "Bake Bread", "Get a loaf of Bread.", "bread")
old("cake", "farm", "The Lie", "Get a Cake. It was here all along.", "cake")
old("upgrade", "mine", "Getting an Upgrade", "Get a Stone Pickaxe.", "stone_pickaxe")
old(
    "fish",
    "hot",
    "Delicious Fish",
    "Pick up cooked Cod or Salmon.",
    "cooked_cod",
    inv(["cooked_cod", "cooked_salmon"]),
)
old(
    "rail",
    "iron",
    "On A Rail",
    "Ride a Minecart for 1 km in total. Transfers count.",
    "rail",
    trig(
        "location",
        player=player(
            {
                "minecraft:type_specific/player": {
                    "stats": [
                        {
                            "type": "minecraft:custom",
                            "stat": "minecraft:minecart_one_cm",
                            "value": {"min": 100000},
                        }
                    ]
                }
            }
        ),
    ),
    "challenge",
)
old(
    "strike",
    "bench",
    "Time to Strike!",
    "Get a Wooden Sword. Mind the grain.",
    "wooden_sword",
)
old(
    "hunter",
    "strike",
    "Monster Hunter",
    "Defeat a monster.",
    "bone",
    "@adventure/kill_a_mob",
)
old("cow", "strike", "Cow Tipper", "Pick up Leather.", "leather")
old(
    "breed",
    "cow",
    "Repopulation",
    "Breed a pair of cows.",
    "wheat",
    trig("bred_animals", parent=ent("cow")),
)
old(
    "pig",
    "cow",
    "When Pigs Fly",
    "Ride a Pig through a fall of more than five blocks.",
    "saddle",
    trig(
        "tick",
        player=player(
            {
                "minecraft:vehicle": {
                    "minecraft:entity_type": "minecraft:pig",
                    "minecraft:movement": {"fall_distance": {"min": 5.01}},
                }
            }
        ),
    ),
    "goal",
)
old(
    "sniper",
    "hunter",
    "Sniper Duel",
    "Shoot a Skeleton from at least 50 blocks away.",
    "bow",
    "@adventure/sniper_duel",
    "challenge",
)
old("diamonds", "iron", "DIAMONDS!", "Get your hands on a Diamond.", "diamond")
old(
    "gift",
    "diamonds",
    "Diamonds to you!",
    "Hand a Diamond to an Allay. A friend in singleplayer counts.",
    "diamond",
    trig(
        "player_interacted_with_entity",
        item={"items": "minecraft:diamond"},
        entity=ent("allay"),
    ),
)
old(
    "nether",
    "diamonds",
    "We Need to Go Deeper",
    "Enter the Nether.",
    "obsidian",
    "@nether/root",
)
old(
    "return",
    "nether",
    "Return to Sender",
    "Send a fireball back to the Ghast that fired it.",
    "fire_charge",
    "@nether/return_to_sender",
    "challenge",
)
old("fire", "nether", "Into Fire", "Obtain a Blaze Rod.", "blaze_rod")
old("brew", "fire", "Local Brewery", "Brew a Potion.", "potion", "@nether/brew_potion")
old("end", "fire", "The End?", "Enter the End.", "ender_eye", "@end/root", "goal")
old(
    "dragon",
    "end",
    "The End.",
    "Defeat the Ender Dragon.",
    "dragon_egg",
    "@end/kill_dragon",
    "challenge",
)
old(
    "enchant",
    "diamonds",
    "Enchanter",
    "Enchant an item at an Enchanting Table.",
    "enchanting_table",
    "@story/enchant_item",
)
old(
    "overkill",
    "enchant",
    "Overkill",
    "Deal at least nine hearts of damage in one hit.",
    "diamond_sword",
    trig("player_hurt_entity", damage={"dealt": {"min": 18}}),
    "challenge",
)
old(
    "books",
    "enchant",
    "Librarian",
    "Get a Bookshelf. Some assembly required.",
    "bookshelf",
)
old(
    "biomes",
    "end",
    "Adventuring Time",
    "Visit every Overworld biome on the modern Adventuring Time list.",
    "diamond_boots",
    "@adventure/adventuring_time",
    "challenge",
)
old(
    "summon",
    "dragon",
    "The Beginning?",
    "Summon the Wither.",
    "wither_skeleton_skull",
    "@nether/summon_wither",
    "goal",
)
old(
    "wither",
    "summon",
    "The Beginning.",
    "Kill the Wither.",
    "nether_star",
    trig("player_killed_entity", entity=ent("wither")),
    "challenge",
)
old(
    "beacon",
    "wither",
    "Beaconator",
    "Bring a full four-level Beacon online.",
    "beacon",
    "@nether/create_full_beacon",
    "challenge",
)
old(
    "apple",
    "upgrade",
    "Overpowered",
    "Find an Enchanted Golden Apple. The recipe is lost to time.",
    "enchanted_golden_apple",
    None,
    "challenge",
)
for key, parent, title, desc, item in [
    (
        "pocket",
        "story/root",
        "Pocket Change",
        "Pick up your first Copper Ingot.",
        "copper_ingot",
    ),
    (
        "bucket",
        "story/smelt_iron",
        "A Drop in the Bucket",
        "Fill a Bucket with water.",
        "water_bucket",
    ),
    (
        "compass",
        "story/smelt_iron",
        "A Sense of Direction",
        "Get a Compass. Try to look confident.",
        "compass",
    ),
    (
        "bedtime",
        "adventure/sleep_in_bed",
        "Five More Minutes",
        "Get a Clock. No snooze button included.",
        "clock",
    ),
    (
        "boots",
        "story/root",
        "Cold Feet",
        "Get a pair of Leather Boots before the snow gets deep.",
        "leather_boots",
    ),
    ("milk", "husbandry/root", "Got Milk?", "Carry a Bucket of Milk.", "milk_bucket"),
    ("jar", "husbandry/root", "Sticky Fingers", "Get a Honey Bottle.", "honey_bottle"),
    (
        "cookie",
        "husbandry/root",
        "Emergency Rations",
        "Keep a Cookie in your inventory.",
        "cookie",
    ),
]:
    k = add("extras/" + key, None, title, desc, item, item)
    advancements[k]["display"].pop("background")
    advancements[k]["parent"] = "minecraft:" + parent
for id in "bench mine hot farm bread cake upgrade strike books".split():
    v = advancements["classic/" + id]
    item = v["display"]["icon"]["id"]
    v["criteria"] = trig("recipe_crafted", recipes=[item])
    v["display"]["description"] = (
        "Craft " + article(item.split(":")[1].replace("_", " ").title()) + "."
        if id != "bread"
        else "Craft a loaf of Bread."
    )
advancements["classic/bench"]["display"]["description"] = (
    "Craft a Crafting Table. Four squares only get you so far."
)
advancements["glass/sheep"]["display"]["title"] = "Is It Cotton Candy?"
advancements["boat/cow"]["display"]["title"] = "The Dairy Ferry"
advancements["extras/bucket"]["display"]["description"] = "Carry a Bucket of Water."
