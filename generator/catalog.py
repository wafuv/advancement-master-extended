from .origins import advancements
from .interactions import label
from .milestones import functions
from .inventory import inc, objective, op
from .pairs import acts, clean_label, run_if, chat_message, pool, score_text
from .expeditions import floors, station_function, props, station_label, missions

objective("all8 native8")
noncount = [
    k
    for k, v in advancements.items()
    if "display" in v and v.get("rewards", {}).get("function") != "fieldnotes:count"
]

assert len(noncount) < 1500
summary8 = (
    [inc("book7", 0), inc("field8", 0), op("native8", "total")]
    + [
        run_if("if entity @s[advancements={fieldnotes:" + k + "=true}]", inc("native8"))
        for k in noncount
    ]
    + [
        op("all8", "native8"),
        "scoreboard players operation @s fn.all8 += @s fn.book7",
        "scoreboard players operation @s fn.all8 += @s fn.field8",
        chat_message(["Advancement Master  ", score_text("all8"), " / 300,384,000"]),
        chat_message(
            [
                "Advancements  ",
                score_text("native8"),
                " / 320,000    Pairs  ",
                score_text("book7"),
                " / 60,000,000",
            ]
        ),
    ]
)
functions["seven/query"] = (
    station_function("summary", summary8)
    + "\n"
    + "\n".join(functions["seven/query"].splitlines()[2:])
    + "\n"
)
assert (
    len(
        {
            (station_label(x) + " " + station_label(y)).casefold()
            for x in floors
            for y in props
        }
    )
    == 992
)
assert len(set(clean_label(label(x)).casefold() for x in pool)) == 1000
assert len(set(row[4].casefold() for row in acts)) == 60
assert not any(
    " · " in s or " / " in s or " + " in s
    for s in [station_label(x) for x in floors + props]
    + [clean_label(label(x)) for x in pool]
    + [r[4] for r in acts]
    + [station_label(x[0]) for x in missions]
)
assert len([k for k in advancements if "display" not in advancements[k]]) == 311
