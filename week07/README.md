# Week 7 — Vision-language-action models: RT-2 → OpenVLA → Octo → π0 → SmolVLA

**Dates:** Tue 2026-12-01 → Mon 2026-12-07
**Artifact (required):** SmolVLA fine-tuned on the V100 on the same 50 Week 4 demos. Report the success over the **20 fixed eval positions** (`policy="SmolVLA"`, `env="real"`) with a Wilson CI, plus the training curve and `results/run.md`.

## Objectives
1. Trace the design choices across the VLA lineage:
   - action tokenisation (RT-2, OpenVLA) vs diffusion and flow action heads (Octo, π0, SmolVLA);
   - frozen vs co-trained backbones;
   - action chunking and asynchronous inference.
2. Know why SmolVLA is the one you can actually fine-tune on a V100: about 450M parameters, a SmolVLM-2 backbone, and a flow-matching action expert.
3. Fine-tune and deploy SmolVLA on the SO-101, under exactly the Week 5 protocol.

## Materials
| What | Where |
|---|---|
| RT-2 | [arXiv:2307.15818](https://arxiv.org/abs/2307.15818) |
| OpenVLA | [arXiv:2406.09246](https://arxiv.org/abs/2406.09246), [code](https://github.com/openvla/openvla) |
| Octo | [arXiv:2405.12213](https://arxiv.org/abs/2405.12213), [code](https://github.com/octo-models/octo) |
| π0 | [arXiv:2410.24164](https://arxiv.org/abs/2410.24164), [openpi](https://github.com/Physical-Intelligence/openpi) |
| SmolVLA | [arXiv:2506.01844](https://arxiv.org/abs/2506.01844), [docs](https://huggingface.co/docs/lerobot/smolvla), [lerobot/smolvla_base](https://huggingface.co/lerobot/smolvla_base) |

## V100 rules for this week (stricter than Week 5)
- SmolVLA's VLM backbone was trained in bf16. Fine-tune with **fp16 autocast + GradScaler**, keeping master weights in fp32.
- Watch for inf/NaN in the first 200 steps. If they appear, keep the vision encoder in fp32, or train entirely in fp32. About 0.45B parameters plus AdamW fits in 32 GB at a reduced batch size.
- Set the attention to `sdpa` or `eager`, never `flash_attention_2`. Run `python -m manip.v100.preflight` on the LeRobot checkout; the policy config must come out clean.
- Expect `code/train_smolvla.sh` and `code/smolvla_v100.yaml`. They are written at the start of the week, after checking the then-current LeRobot SmolVLA config for its dtype and attention defaults.

## Exercises
**E1 — Lineage table.** In `notes/`, build one row per model (RT-2, OpenVLA, Octo, π0, SmolVLA) with these columns:
- backbone,
- parameter count,
- action representation,
- action head,
- chunking (yes/no),
- training data,
- whether it can be fine-tuned on one V100.

**E2 — Fine-tune.** Start from `lerobot/smolvla_base`, using the same dataset and instruction as Week 4. Record the steps, batch size, wall-clock time and peak memory.

**E3 — Evaluate.** Run 20 trials at the fixed positions with `TrialLog`. Use asynchronous inference if the laptop is too slow for synchronous inference, and note which mode you used.

## Done when
- [ ] SmolVLA k/20 [CI], `results/run.md` and the loss curve are in `results/`.
- [ ] The lineage table is in `notes/`.
- [ ] `PROGRESS.md` is updated.
