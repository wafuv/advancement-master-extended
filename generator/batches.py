from .pairs import pair_checks, pair_second_checks
from .interactions import label
from .milestones import resources, functions, story, tier
from .inventory import add_challenge, award, cond, inc, objective, op, st, sub
from .pairs import (
    acts,
    clean_label,
    coordinate_check,
    run_if,
    pair_function,
    pool,
    weird7,
)

# Each stat has a small fan-out only when it changes.
objective("batch7")
batches = [[] for _ in range(40)]
for i, x in enumerate(pool):
    for j, (ty, cat, verb) in enumerate(
        [("picked_up", "select", "Pick up"), ("dropped", "offhand", "Drop")]
    ):
        obj = "p7" + str(i * 2 + j)
        old = "z" + obj
        functions["load"] += (
            f"scoreboard objectives add fn.{obj} minecraft.{ty}:minecraft.{x}\n"
        )
        objective(old)
        lines = [op(old, obj)]
        for n in [10, 32, 64, 100, 256, 512, 1000, 4096, 10000]:
            k = f"bulk/{ty}/{x}/{n}"
            add_challenge(
                k,
                ("In" if j == 0 else "Out") + " · " + label(x) + f" × {n:,}",
                verb
                + f" a cumulative {n:,} × {label(x)} in Survival. The same items can count again.",
                x,
                tier(n, 100, 1000),
                cat=cat,
                par=story,
            )
            lines.append(award(cond(obj, str(n) + ".."), k))
        batches[i % 40].append(
            run_if(
                cond(obj, "10..") + f" unless score @s fn.{obj} = @s fn.{old}",
                sub("seven/volume/" + obj, lines),
            )
        )
pair_checks += (
    [inc("batch7")]
    + [
        run_if(cond("batch7", i), sub("seven/batches/" + str(i), lines))
        for i, lines in enumerate(batches, 1)
    ]
    + [run_if(cond("batch7", "40.."), st("batch7", 0))]
)
objective("away7")
pair_second_checks += [
    run_if(
        "if dimension overworld positioned 0 ~ 0 if entity @s[distance=100000..]",
        st("away7", 1),
    )
]
weird7(
    "home",
    "Geographically Challenged",
    "Travel 100,000 blocks from the Overworld origin and return to X 0, Z 0.",
    "recovery_compass",
    "if dimension overworld " + cond("away7", 1) + " " + coordinate_check(0, None, 0),
)
pair_function("fast", pair_checks)
pair_function("second", pair_second_checks)
assert len(set(clean_label(label(x)) for x in pool)) == 1000
assert len(set(row[4] for row in acts)) == 60
assert all(
    "flying" not in k or "is_fall_flying" in str(v)
    for k, v in resources.items()
    if k == "predicate/seven/flying"
)
