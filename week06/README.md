# Week 6 — Vision-language models and zero-shot grounding

**Dates:** Tue 2026-12-01 → Mon 2026-12-07
**Artifact (required):** zero-shot grounding accuracy on **your own arm camera**. Use ≥ 100 labelled frames from the Week 4 setup. Compare ≥ 2 models (e.g. OWLv2 vs PaliGemma 2 detect, plus SigLIP crop re-ranking) and report the accuracy with a Wilson CI per model (`results/grounding.csv`, `results/summary.md`, plus a grid of example detections).

## Objectives
1. Understand contrastive image-text pretraining (CLIP and SigLIP: softmax vs sigmoid loss) and what the embeddings can and cannot do (counting, spatial relations).
2. Understand how a VLM (PaliGemma) bolts a vision encoder onto a language model, and how it is prompted for detection.
3. Measure grounding on your own setup, under your lighting. This is the perception front-end for the VLA weeks and for SignBridge's "on-robot perception".

## Materials
| What | Where |
|---|---|
| CLIP: Radford et al. | [arXiv:2103.00020](https://arxiv.org/abs/2103.00020) |
| SigLIP: Zhai et al. | [arXiv:2303.15343](https://arxiv.org/abs/2303.15343); SigLIP 2 [arXiv:2502.14786](https://arxiv.org/abs/2502.14786) |
| PaliGemma, PaliGemma 2 | [arXiv:2407.07726](https://arxiv.org/abs/2407.07726), [arXiv:2412.03555](https://arxiv.org/abs/2412.03555) |
| OWLv2 (open-vocabulary detection) | [arXiv:2306.09683](https://arxiv.org/abs/2306.09683) |
| Grounding DINO (optional) | [arXiv:2303.05499](https://arxiv.org/abs/2303.05499) |
| Checkpoints | [google/siglip-so400m-patch14-384](https://huggingface.co/google/siglip-so400m-patch14-384), [google/owlv2-base-patch16-ensemble](https://huggingface.co/google/owlv2-base-patch16-ensemble), [google/paligemma2-3b-pt-224](https://huggingface.co/google/paligemma2-3b-pt-224) (gated: accept the licence) |

## V100 and CPU notes
- Inference only. OWLv2-base and SigLIP run on the laptop CPU, slowly but usably for 100 frames. PaliGemma 2 3B goes on the V100.
- Load PaliGemma with `torch_dtype=torch.float16` and `attn_implementation="sdpa"`. Gemma-family checkpoints were trained in bf16 and **can overflow in fp16**. If outputs are NaN or garbage, fall back to fp32 (3B × 4 bytes = 12 GB, which fits in 32 GB).
- Run the preflight on any example notebook or script before you use it.

## Exercises
**E1 — Label set.** Pull 100+ frames from the Week 4 dataset videos, plus 20 with distractor objects. Label the boxes for 3–5 referring expressions ("the red cube", "the cube nearest the gripper", "the target square").

**E2 — Zero-shot evaluation.** Create `code/ground_eval.py`:
- A hit is IoU ≥ 0.5, or the box centre within 15 px for small objects. Fix the criterion before you run.
- Report accuracy per model and per expression type. Spatial-relation phrases are expected to be worse; check whether they are.

**E3 — Into frame M.** Map the best model's box centres through your Week 4 homography. Report the cube localisation error in mm, compared with your colour-threshold baseline.

## Done when
- [ ] `results/summary.md` has per-model accuracy with a CI, the error in mm, and failure examples.
- [ ] `PROGRESS.md` is updated.
