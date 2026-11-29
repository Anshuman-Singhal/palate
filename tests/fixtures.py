"""Human judgment fixture profiles F1 to F4, per plan Section 11.5.

Pick ids were chosen after the catalog was curated. Each fixture states
properties in the tests, not exact expected recommendation lists.
"""

# F1, The Slow Sci-Fi Thinker: 6 picks, movies and books, slow and
# philosophical, built on time, memory, and father and son themes.
F1 = [
    "mov-arrival",
    "mov-blade-runner-2049",
    "mov-the-tree-of-life",
    "bok-exhalation",
    "bok-the-left-hand-of-darkness",
    "bok-dune",
]

# F2, The Warm Comfort Seeker: 7 picks across all 4 categories, warm,
# hopeful, food and friendship centred, low darkness.
F2 = [
    "mov-paddington-2",
    "alb-fleet-foxes",
    "alb-the-record",
    "bok-a-gentleman-in-moscow",
    "bok-braiding-sweetgrass",
    "res-dishoom",
    "res-tartine-bakery",
]

# F3, The Dark Intense: 6 picks, movies and albums, bleak, high
# intensity, high darkness, high complexity.
F3 = [
    "mov-alien",
    "mov-there-will-be-blood",
    "mov-get-out",
    "alb-unknown-pleasures",
    "alb-ok-computer",
    "alb-kid-a",
]

# F4, The Playful Nostalgic: 8 picks across all 4 categories, humorous,
# nostalgic, playful, mid complexity.
F4 = [
    "mov-amelie",
    "mov-the-princess-bride",
    "alb-norman-rockwell",
    "alb-igor",
    "bok-tomorrow-x3",
    "bok-the-anthropocene-reviewed",
    "res-dishoom",
    "res-katzs-delicatessen",
]

FIXTURES = {"F1": F1, "F2": F2, "F3": F3, "F4": F4}
