# Homework 2: Media Agent

Module 2 of *Production AI Agents for Generative Media* (DataTalksClub, 2026 cohort).
Spec: [`cohorts/2026/homework/02-multi-agent-media-workflows/homework.md`](https://github.com/DataTalksClub/production-ai-agents-for-media-generation/blob/main/cohorts/2026/homework/02-multi-agent-media-workflows/homework.md)

Idea used in Q1–Q3: *Leo's birthday card — a red bicycle with a big bow, green lawn, sunny morning, balloons on a fence.*

## Answers

| Q | Answer | Notebook |
|---|---|---|
| Q1 — tool calls with an Endpoint | **3** (start_endpoint → generate_image → stop_endpoint) | [`hw2-q1.ipynb`](hw2-q1.ipynb) |
| Q2 — images from the Job (`len(options)`) | **4** (the 6-prompt call was refused with `ModelRetry`, the retry sent 4) | [`hw2-q2-q3.ipynb`](hw2-q2-q3.ipynb) |
| Q3 — cost per image with a Job | **$0.03** (Job 206 s → $0.1185 / 4 images = $0.0296) | [`hw2-q2-q3.ipynb`](hw2-q2-q3.ipynb) |
| Q4 — PASS count with a shorter brief | **2** | [`hw2-q4-q6.ipynb`](hw2-q4-q6.ipynb) |
| Q5 — verdicts matching the reference (of 15) | **15** | [`hw2-q4-q6.ipynb`](hw2-q4-q6.ipynb) |
| Q6 — reviews with `Card(max_batches=1)` | **2** (no video made) | [`hw2-q4-q6.ipynb`](hw2-q4-q6.ipynb) |

## Notes

- **Q4:** without "readable text or letters" in the brief, the judge (`zai-org/GLM-5.3-Flash`) passed
  `h100_k01_illustration.png`, the image with the artist's signature in the corner. The judge only
  checks what the brief says.
- **Q5:** with the full brief, 15/15 verdicts matched the reference — the judge was consistent on these 3 images.
- **Q6:** both images in the first batch got `RETRY` (a child's face; a signature). The tool refused a second
  batch, `generate_video` was never allowed, `card.clips` is `None`.

## Running on Windows

- The `nebius` CLI has no Windows build, so it runs in WSL Ubuntu. `gpu_utils.nebius()` reads the command
  from `NEBIUS_CMD` (e.g. `wsl -d Ubuntu -- /home/<user>/.nebius/bin/nebius`); the CLI profile is copied to
  `%USERPROFILE%\.nebius` so the Python SDK (`nebius-serverless`) uses it too.
- The Nebius Python SDK asks for `certifi-win32`, which is no longer on PyPI; `certifi_win32.py` here is a
  tiny shim that points it to `certifi`'s CA bundle.
- The project had no default VPC network, so Endpoints/Jobs failed validation until
  `nebius vpc network create-default` was run.
- `.env` (not committed): `NEBIUS_API_KEY`, `NEBIUS_CMD`, `BUCKET`, `AWS_PROFILE` (an AWS CLI profile with a
  Nebius Object Storage access key).
