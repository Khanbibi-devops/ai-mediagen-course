# Homework 3: Factory Scale Challenge

200 personalized storybook illustrations ("panda and friends", idea from HW1) on Nebius Serverless
Spot Jobs (H100, `eu-north1`), with one deliberately interrupted Job and a resume Job.

## Files

- `make_orders.py` → `orders.csv`: fills `wish`, `greeting`, `prompt` for the 200-row `kids.csv`
  (each child + their gift + a panda / fox / bunny / turtle friend), validated with `load_kids`.
- `run_batch.py`: the whole run, using the course helpers (`batch_jobs`, `spot_resume`,
  `batch_costs.review_picture`). Steps `--step text --step illustration`, every Job with
  `--preemptible --follows-spot-price`, 1h timeout.
- `gemma_fix.py`: Gemma on Token Factory rejected two system messages from pydantic-ai
  ("roles must alternate"); the transport merges them into one.
- `summary.json` (homework template), `details.json` (per-Job time/cost, verdicts, every review),
  `run1.log` / `run2.log`, `images/` (samples).

## Plan and limits (chosen before launch)

- 4 groups of 50 orders, at most 2 Spot Jobs at once (quota: 2 preemptible VMs).
- Budget $3.00, deadline 100 min, minimum judge pass rate 50%.
- Spot rate $0.85 / H100-hour, judge price $0.10 / $0.30 per M tokens (course example rates).

## Interrupt and resume

1. `g01` ran a pausing worker; after 5 saved pictures (k01–k05) it was cancelled and the PNG
   fingerprints (sha256) were saved (`before-resume.json` in the bucket).
2. The replacement Job `g01-resume` got only the other 45 IDs (k06–k50).
3. Its `metrics_batch.json` illustration timings list exactly k06–k50 → **0 redraws**;
   the 5 originals have the same sha256 after recovery.

## Results

| | |
|---|---|
| Orders / complete PNGs | 200 / 200 |
| Jobs | 5 (g01 cancelled, g01-resume, g02, g03, g04) |
| Peak parallel Spot Jobs | 2 |
| Wall time, first submit → final outcome (incl. judging) | 57.5 min |
| GPU cost (all 5 Jobs incl. interrupted) | $0.527 |
| Judge cost | $0.013 |
| **Total** | **$0.54** |
| Judge: PASS / RETRY / UNPARSEABLE | 41 / 105 / 54 |
| Redrawn on resume | 0 |

Outcome: all 200 pictures completed within budget and deadline, but the judge pass rate
(41/146 reviewed = 28%) is below my 50% minimum. The brief asks for "a child using this gift",
and the judge often flagged a gift that was only held, not used, or the extra animal friend.
54 reviews failed (network timeouts while my laptop's connection dropped) and count as not reviewed.

## Answers

1. Minutes from first submission to end: **57.5** (~58)
2. Peak Spot Jobs at once: **2**
3. Estimated cost incl. recovery and reviews: **$0.54**
4. Previously saved pictures redrawn: **0**

![sample](images/g02-k60.png)
