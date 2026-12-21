"""Fill wish, greeting and prompt for the 200-order kids.csv (idea from HW1: panda and friends)."""

import csv
import sys
from pathlib import Path

COURSE = Path(r"C:\projects\production-ai-agents-for-media-generation")
SRC = COURSE / "examples" / "mediafactory" / "data" / "kids.csv"
OUT = Path(__file__).with_name("orders.csv")

FRIENDS = ["a friendly giant panda", "a little red fox", "a fluffy white bunny", "a wise old turtle"]
PLACES = [
    "a sunny bamboo forest",
    "a flower meadow at golden hour",
    "a cozy snowy village",
    "a starry night garden",
]

rows = list(csv.DictReader(SRC.open(newline="", encoding="utf-8")))
for i, row in enumerate(rows):
    friend, place = FRIENDS[i % 4], PLACES[(i // 4) % 4]
    gift = row["wishlist"]
    row["wish"] = f"{row['name']} wishes for {gift} to share adventures with {friend}."
    row["greeting"] = (
        f"Hi {row['name']}! Your new friend, {friend}, can't wait to try {gift} with you. "
        "Have a wonderful holiday!"
    )
    row["prompt"] = (
        f"Children's storybook illustration, soft watercolor, warm colors. "
        f"A happy {row['age']}-year-old child happily playing with {gift}, "
        f"together with {friend}, in {place}. Cute, gentle, detailed, no text."
    )

with OUT.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)

# Validate with the worker's own load_kids
sys.path.insert(0, str(COURSE / "01-consistent-media-generation-on-serverless-gpus" / "code"))
from batch_inference import load_kids  # noqa: E402

kids = load_kids(1000, OUT)
assert len(kids) == 200 and len({k.id for k in kids}) == 200
print(f"{len(kids)} orders OK -> {OUT}")
print(kids[0].prompt)
