"""Homework 3: 200 orders on Spot Jobs, one interrupted group with a resume Job, judge, summary.

Uses the course helpers from 03-batch-media-generation-at-scale/code. On Windows the nebius CLI
runs inside WSL, so `cli` is patched to call it there and to rewrite C:\\ paths to /mnt/c/.
Run:  python -u run_batch.py
"""

import asyncio
import json
import os
import re
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

HERE = Path(__file__).parent
COURSE = Path(r"C:\projects\production-ai-agents-for-media-generation")
sys.path.insert(0, str(COURSE / "03-batch-media-generation-at-scale" / "code"))
os.environ["AWS_PROFILE"] = "nebius-hw3"
# judge key (Token Factory) from the HW2 .env; never printed
for line in (HERE.parent / "hw2" / ".env").read_text().splitlines():
    if line.startswith("NEBIUS_API_KEY="):
        os.environ.setdefault("NEBIUS_API_KEY", line.split("=", 1)[1].strip())

import batch_costs  # noqa: E402
import batch_jobs  # noqa: E402
import spot_resume  # noqa: E402

NEBIUS = ["wsl", "-d", "Ubuntu", "--", "/home/bibi/.nebius/bin/nebius"]


def to_wsl(arg: str) -> str:
    return re.sub(
        r"([A-Za-z]):\\([^:]*)",
        lambda m: f"/mnt/{m[1].lower()}/" + m[2].replace("\\", "/"),
        arg,
    )


def cli(*args: str) -> str:
    result = subprocess.run([*NEBIUS, *map(to_wsl, args)], capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip())
    return result.stdout.strip()


for module in (batch_jobs, spot_resume, batch_costs):
    module.cli = cli

from batch_costs import review_picture  # noqa: E402
from batch_jobs import TERMINAL, SpotBatch, read_rows  # noqa: E402
import gemma_fix  # noqa: E402
import module2  # noqa: E402

module2.judge_model = gemma_fix.judge_model  # one system message for Gemma
from module2 import LLMPrice, live_judge  # noqa: E402
from spot_resume import (  # noqa: E402
    cancel_and_wait,
    drawn_order_ids,
    fingerprints,
    finished_time,
    first_snapshot,
    job_info,
    submit_pausing_worker,
    wait_for_pictures,
)

# ---- limits chosen before launch -------------------------------------------------------------
BUCKET = "hw3-khanbibi-panda"
RUN_ID = "hw3-panda-200"
GROUP_SIZE = 50
PARALLEL = 2  # quota: 2 preemptible VMs per region
PAUSE_AFTER = 5  # interrupt g01 after 5 saved pictures
SPOT_RATE = 0.85  # USD per H100-hour (course example rate)
JUDGE_PRICE = LLMPrice(input_per_m=0.10, output_per_m=0.30)
BUDGET_USD = 3.00
DEADLINE_MIN = 100
MIN_PASS_RATE = 0.50

STATE = HERE / "state.json"


def log(*a):
    print(datetime.now().strftime("%H:%M:%S"), *a, flush=True)


def save_state(state):
    STATE.write_text(json.dumps(state, indent=2))


def job_seconds(batch, label, job_id, interrupted=False):
    job = job_info(job_id)
    created = datetime.fromisoformat(job["metadata"]["created_at"])
    try:
        fin = finished_time(
            batch, label, job, fallback_key="before-resume.json" if interrupted else None
        )
    except ValueError:
        fin = datetime.now(UTC)
    return (fin - created).total_seconds(), job["status"]["state"]


async def review_all(batch, plan, jobs):
    judge = live_judge()
    sem = asyncio.Semaphore(8)

    async def one(label, order):
        brief = (
            f"Storybook scene: {order['prompt']}\n"
            f"Must show: a child using this gift: {order['wishlist']}.\n"
            "Must not show: lettering or logos."
        )
        async with sem:
            for attempt in range(3):
                try:
                    return await review_picture(
                        batch, label, jobs[label], order, judge, brief=brief
                    )
                except Exception as exc:  # network hiccup: retry
                    log("review error", order["id"], exc)
                    await asyncio.sleep(3)
            return {"id": order["id"], "verdict": "UNPARSEABLE", "tokens_in": 0, "tokens_out": 0}

    return await asyncio.gather(*(one(label, o) for label, o in plan))


def main():
    orders = read_rows(HERE / "orders.csv")
    batch = SpotBatch(BUCKET, run_id=RUN_ID)
    batch.show_account()
    groups = {
        f"g{i + 1:02d}": orders[s : s + GROUP_SIZE]
        for i, s in enumerate(range(0, len(orders), GROUP_SIZE))
    }
    state = json.loads(STATE.read_text()) if STATE.exists() else {"jobs": {}}
    jobs = state["jobs"]
    if "t0" not in state:
        state["t0"] = datetime.now(UTC).isoformat()
    t0 = datetime.fromisoformat(state["t0"])
    peak = 0

    def elapsed_min():
        return (datetime.now(UTC) - t0).total_seconds() / 60

    # 1. interrupted group + one normal group in parallel
    if "g01" not in jobs:
        jobs["g01"] = submit_pausing_worker(batch, "g01", groups["g01"], PAUSE_AFTER)
        save_state(state)
        log("submitted g01", jobs["g01"])
    if "g02" not in jobs:
        jobs["g02"] = batch.submit("g02", groups["g02"])
        save_state(state)
        log("submitted g02", jobs["g02"])
    peak = 2

    if "before" not in state:
        wait_for_pictures(batch, jobs["g01"], "g01", PAUSE_AFTER)
        log("g01 reached checkpoint, cancelling")
        cancel_and_wait(jobs["g01"], "g01")
        before = first_snapshot(batch, "g01")
        state["before"] = sorted(before)
        state["before_fp"] = {k: v["sha256"] for k, v in before.items()}
        save_state(state)
        log("complete before interruption:", state["before"])

    remaining = [o for o in groups["g01"] if o["id"] not in state["before"]]
    if "g01-resume" not in jobs:
        jobs["g01-resume"] = batch.submit("g01-resume", remaining)
        save_state(state)
        log("submitted g01-resume with", len(remaining), "orders", jobs["g01-resume"])

    # 2. keep up to PARALLEL Jobs running until all groups are done
    queue = [g for g in groups if g not in ("g01", "g02") and g not in jobs]
    active = ["g02", "g01-resume"] + [g for g in groups if g in jobs and g not in ("g01", "g02")]
    finished = {}
    outcome = "completed"
    while active or queue:
        for label in list(active):
            st = job_info(jobs[label])["status"]["state"]
            if st in TERMINAL:
                finished[label] = st
                active.remove(label)
                log(label, st)
        while queue and len(active) < PARALLEL:
            g = queue.pop(0)
            try:
                jobs[g] = batch.submit(g, groups[g])
            except RuntimeError as exc:
                log("submit failed, will retry:", exc)
                queue.insert(0, g)
                break
            active.append(g)
            save_state(state)
            log("submitted", g, jobs[g])
        peak = max(peak, len(active))
        spent = sum(
            job_seconds(batch, lb, jid, lb == "g01")[0] for lb, jid in jobs.items()
        ) * SPOT_RATE / 3600
        if spent > BUDGET_USD or elapsed_min() > DEADLINE_MIN:
            outcome = f"stopped by limit: spent ${spent:.2f}, {elapsed_min():.0f} min"
            log(outcome)
            for lb in active:
                cancel_and_wait(jobs[lb], lb)
            break
        if active or queue:
            time.sleep(20)
    state["peak"] = peak
    save_state(state)

    # 3. proof of the resume
    drawn = drawn_order_ids(batch, "g01-resume")
    after = fingerprints(batch, "g01")
    redrawn = sorted(drawn & set(state["before"]))
    unchanged = all(after[k]["sha256"] == v for k, v in state["before_fp"].items())
    log("drawn on resume:", len(drawn), "redrawn:", redrawn, "originals unchanged:", unchanged)

    # 4. judge every saved picture
    plan = []
    for label, group in groups.items():
        for o in group:
            if label == "g01" and o["id"] not in state["before"]:
                plan.append(("g01-resume", o))
            else:
                plan.append((label, o))
    log("reviewing", len(plan), "pictures")
    reviews = asyncio.run(review_all(batch, plan, jobs))
    verdicts = {}
    for r in reviews:
        verdicts[r["verdict"]] = verdicts.get(r["verdict"], 0) + 1
    completed = sorted(r["id"] for r in reviews if r["verdict"] not in ("MISSING", "INVALID"))
    reviewed = sum(1 for r in reviews if r["verdict"] in ("PASS", "RETRY"))
    accepted = verdicts.get("PASS", 0)
    tin = sum(r.get("tokens_in", 0) for r in reviews)
    tout = sum(r.get("tokens_out", 0) for r in reviews)
    judge_usd = JUDGE_PRICE.cost(tin, tout)

    per_job = {}
    for lb, jid in jobs.items():
        sec, st = job_seconds(batch, lb, jid, lb == "g01")
        per_job[lb] = {"id": jid, "state": st, "seconds": round(sec, 1),
                       "usd": round(sec * SPOT_RATE / 3600, 4)}
    gpu_usd = sum(j["usd"] for j in per_job.values())
    wall = elapsed_min()
    pass_rate = accepted / reviewed if reviewed else 0
    if outcome == "completed" and pass_rate < MIN_PASS_RATE:
        outcome = f"completed; judge pass rate {pass_rate:.0%} below the {MIN_PASS_RATE:.0%} minimum"

    summary = {
        "records": len(orders),
        "completed_records": len(completed),
        "outcome": outcome,
        "job_ids": [j["id"] for j in per_job.values()],
        "peak_parallel_jobs": peak,
        "actual_wall_min": round(wall, 1),
        "total_cost_usd": round(gpu_usd + judge_usd, 4),
        "accepted_illustrations": accepted,
        "reviewed_illustrations": reviewed,
        "completed_before_interruption": state["before"],
        "generated_on_resume": sorted(drawn),
        "regenerated_count": len(redrawn),
    }
    details = {
        "limits": {"budget_usd": BUDGET_USD, "deadline_min": DEADLINE_MIN,
                   "min_pass_rate": MIN_PASS_RATE, "spot_usd_per_hour": SPOT_RATE},
        "jobs": per_job,
        "gpu_usd": round(gpu_usd, 4),
        "judge_usd": round(judge_usd, 4),
        "judge_tokens": {"in": tin, "out": tout},
        "verdicts": verdicts,
        "pass_rate": round(pass_rate, 3),
        "originals_unchanged_after_resume": unchanged,
        "reviews": reviews,
    }
    (HERE / "summary.json").write_text(json.dumps(summary, indent=2))
    (HERE / "details.json").write_text(json.dumps(details, indent=2))
    log("SUMMARY", json.dumps(summary, indent=2))
    log("gpu_usd", gpu_usd, "judge_usd", judge_usd, "verdicts", verdicts)


if __name__ == "__main__":
    main()
