"""Summarise trial logs as markdown.

    python -m manip.eval.report week05/results/trials.csv
    python -m manip.eval.report week05/results/trials.csv week07/results/trials.csv --compare ACT SmolVLA
    python -m manip.eval.report signbridge/.../trials.csv --metric false_action

Summary: per (policy, task, env): n, k, rate, Wilson CI.
Comparison: per (task, env) present for both policies: difference (A - B) with Newcombe
and bootstrap CIs, Cohen's h, and Fisher exact p - or, if both policies have the same
trial ids (paired design), paired bootstrap and exact McNemar p.
"""
from __future__ import annotations

import argparse
import sys
from collections import defaultdict

from manip.eval.stats import (
    bootstrap_diff_ci,
    cohens_h,
    describe_h,
    fisher_exact_p,
    mcnemar_exact_p,
    newcombe_diff_ci,
    wilson_ci,
)
from manip.eval.trials import load_trials


def _group(rows: list[dict], metric: str) -> dict[tuple[str, str, str], dict[int, int]]:
    g: dict[tuple[str, str, str], dict[int, int]] = defaultdict(dict)
    for r in rows:
        key = (r["policy"], r["task"], r["env"])
        if r["trial"] in g[key]:
            raise ValueError(f"duplicate trial {r['trial']} for {key}")
        g[key][r["trial"]] = r[metric]
    return g


def summary_table(rows: list[dict], metric: str = "success", conf: float = 0.95) -> str:
    g = _group(rows, metric)
    out = [
        f"| policy | task | env | n | k | {metric} rate | {int(conf * 100)}% Wilson CI |",
        "|---|---|---|---:|---:|---:|---|",
    ]
    for (policy, task, env), trials in sorted(g.items()):
        n, k = len(trials), sum(trials.values())
        lo, hi = wilson_ci(k, n, conf)
        out.append(f"| {policy} | {task} | {env} | {n} | {k} | {k / n:.2f} | [{lo:.2f}, {hi:.2f}] |")
    return "\n".join(out)


def compare_table(rows: list[dict], a: str, b: str, metric: str = "success", conf: float = 0.95, seed: int = 0) -> str:
    g = _group(rows, metric)
    pairs = sorted({(t, e) for (p, t, e) in g if p == a} & {(t, e) for (p, t, e) in g if p == b})
    if not pairs:
        return f"No (task, env) with trials for both {a!r} and {b!r}."
    out = [
        f"| task | env | design | {a} | {b} | diff ({a}-{b}) | Newcombe CI (unpaired) | bootstrap CI | Cohen's h | p |",
        "|---|---|---|---:|---:|---:|---|---|---|---:|",
    ]
    for task, env in pairs:
        ta, tb = g[(a, task, env)], g[(b, task, env)]
        paired = set(ta) == set(tb)
        ids = sorted(ta)
        xa = [ta[i] for i in ids] if paired else list(ta.values())
        xb = [tb[i] for i in ids] if paired else list(tb.values())
        ka, na, kb, nb = sum(xa), len(xa), sum(xb), len(xb)
        d, nlo, nhi = newcombe_diff_ci(ka, na, kb, nb, conf)
        _, blo, bhi = bootstrap_diff_ci(xa, xb, conf=conf, seed=seed, paired=paired)
        h = cohens_h(ka / na, kb / nb)
        p = mcnemar_exact_p(xa, xb) if paired else fisher_exact_p(ka, na, kb, nb)
        out.append(
            f"| {task} | {env} | {'paired/McNemar' if paired else 'indep/Fisher'} | {ka}/{na} | {kb}/{nb} | "
            f"{d:+.2f} | [{nlo:+.2f}, {nhi:+.2f}] | [{blo:+.2f}, {bhi:+.2f}] | {h:+.2f} ({describe_h(h)}) | {p:.3f} |"
        )
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv", nargs="+", help="trial log CSV(s) written by manip.eval.TrialLog")
    ap.add_argument("--compare", nargs=2, metavar=("A", "B"), help="compare policy A against policy B")
    ap.add_argument("--metric", default="success", choices=["success", "false_action"])
    ap.add_argument("--conf", type=float, default=0.95)
    ap.add_argument("--seed", type=int, default=0, help="bootstrap RNG seed")
    args = ap.parse_args(argv)

    rows = load_trials(*args.csv)
    print(summary_table(rows, args.metric, args.conf))
    if args.compare:
        print()
        print(compare_table(rows, *args.compare, metric=args.metric, conf=args.conf, seed=args.seed))
    return 0


if __name__ == "__main__":
    sys.exit(main())
