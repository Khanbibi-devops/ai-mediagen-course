# Homework 1: Panda and friends on a GPU

10 images of four original cartoon characters, generated in one run with Sana on a Nebius Serverless Endpoint, with the cost per image. Idea and prompts: [idea.md](idea.md). Code: [hw1_panda.ipynb](hw1_panda.ipynb). Raw numbers: [metrics.json](metrics.json).

![Panda and fox cub building a snowman](images/05-panda-fox-snowman.png)

## Run

| | |
|---|---|
| Model | `Efficient-Large-Model/Sana_1600M_1024px_diffusers` |
| How | Endpoint from the Sana template, called from a notebook on my laptop |
| GPU | 1 × L40S Intel (`gpu-l40s-a`, `1gpu-8vcpu-32gb`), preemptible, eu-north1 |
| Date | 2026-11-29 |
| Images | 10 in one run, 512×512, seed 7 |

## Times

| Step | Seconds |
|---|---|
| Startup (Create → `RUNNING`) | 120 |
| Model load (`RUNNING` → model answers) | 1 * |
| Per image | 6.16, 2.31, 2.30, 2.22, 2.33, 2.32, 2.34, 2.33, 2.35, 2.33 |
| **Median per image** | **2.33** |

Times per image are measured on the laptop, network included. The first image is slower (warm-up).

\* Startup comes from the console clock (Create clicked 21:30, `RUNNING` at 21:32), so it is accurate to the minute only. The model load is understated: the notebook started measuring a few minutes after `RUNNING`, when the model had already loaded. A real model load would add a few cents at most to the fixed cost per run.

## Cost

Price: **$0.7492 per hour**, preemptible L40S Intel in eu-north1 = GPU $0.65 + 8 vCPU × $0.006 + 32 GiB × $0.0016 ([Nebius pricing](https://docs.nebius.com/compute/resources/pricing)). The container disk is left out, as in lesson 05.

- Marginal cost per image: `c = rate × t_gen` = $0.000484
- Fixed cost per run: `F = rate × (t_start + t_load)` = $0.0251
- Projected cost per image, `F / N + c`:

| N | USD per image |
|---|---|
| 1 | 0.0256 |
| 10 | 0.0030 |
| 100 | 0.00074 |
| **1000** | **0.00051** |

## Consistency: what I saw

Sana draws cute characters but doesn't keep the details apart when they share a scene.

- **Solo shots:** the panda's backpack came out red with yellow straps, not yellow.
- **Two characters (scene 5):** the fox cub "borrowed" the panda's red scarf and yellow backpack.
- **Whole team (scenes 8 and 10):** the bunny is missing from both. In the picnic, the turtle got the fox's glasses and a fox tail. At the birthday, the fox wears a red scarf and the turtle has no cap.

Traits leak between characters exactly as expected in group shots. A fixed seed and the same text per character are not enough. Next ideas: fewer characters per scene, or generating characters separately and compositing.

## Answers

1. **Idea:** Four original cartoon characters (a panda, a fox cub, a bunny and a turtle) for future YouTube Shorts mini-cartoons. I want to know if one image model keeps the same characters consistent across scenes before building a series on it.
2. **Model:** Sana 1.6B (`Efficient-Large-Model/Sana_1600M_1024px_diffusers`)
3. **Modality:** Image
4. **How:** Endpoint
5. **GPU:** L40S
6. **Median generation time:** 2.33 s
7. **Projected cost per asset at N = 1000:** $0.00051
