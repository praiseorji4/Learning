# SignBridge evaluation protocol (draft v0, freeze before sprint 2 runs)

## Definitions
- **Trial:** one intended user input followed by the system's response, within a 10 s window. The input is either one command sign or one negative input.
- **Success (command trial):** the arm completes the intended command's motion primitive, inside its tolerance, without any other motion first. A correct confirmation that the user accepts and that is followed by correct motion also counts as success. Report the **confirmation rate** separately.
- **False action:** the arm starts *any* motion that does not match the intent. That covers a wrong command, or motion on a negative input. A confirmation prompt is **not** a false action.
- **Negative input:** a non-command gesture, an idle hand, a near-miss sign (similar handshape), or someone else signing in the background.

## Fixed counts per condition (decide before running; never top up after seeing results)
| Set | Trials per env | Purpose |
|---|---|---|
| Commands | 10 per command × 8–10 commands = 80–100 | success rate, per-command breakdown |
| Negatives | 50 | false-action rate on non-commands |
| Held-out signer | ≥ 20 commands + 10 negatives | generalisation; at least one Deaf NSL user not in the training data |

At n = 100, the Wilson 95% CI on a false-action rate of 2/100 is [0.6%, 7.0%]. That is the precision this design can claim. A rate of 0 out of n bounds the true rate at about 3/n, so state the upper bound and not "zero".

## Twin vs hardware
1. **Stage A (paired).** Record every input as a clip once. Replay the identical clips through the pipeline into (i) the twin and (ii) the real arm. Same `trial` ids give a paired comparison (McNemar / paired bootstrap).
2. **Stage B (live).** Live signing on the hardware only, using the same counts. This tests the real loop: latency, the user's reaction to confirmations, and lighting.
3. "Deployed unchanged" means the same model file hash, threshold, command map and code commit for twin and real. Record all four in `results/run.md`.

## Logging and analysis
Use `manip.eval.TrialLog`, one row per trial:
- `policy`: `signbridge-<version>-tau<threshold>`
- `task`: the command name, or `negative:<type>`
- `env`: `twin` | `real`
- `success`, `false_action`, `notes`: the confirmation prompt, the recognised label, and the confidence

```bash
python -m manip.eval.report signbridge/sprint4-ship/results/trials.csv                       # success
python -m manip.eval.report signbridge/sprint4-ship/results/trials.csv --metric false_action # false actions
```
For a twin vs real comparison, write the rows with `policy` set to `twin`/`real` in a derived CSV, then use `--compare real twin`, or compare by hand with `manip.eval.stats` (Newcombe CI, McNemar).

## Threshold selection (sprint 3)
1. Sweep τ over the recogniser's confidence on the **validation** clips, not the test clips.
2. For each τ, plot the false-action rate vs the confirmation rate.
3. Choose τ for a target such as "false-action rate upper CI bound ≤ 5% with confirmation rate ≤ 30%".
4. Freeze τ, then run the test protocol once.
