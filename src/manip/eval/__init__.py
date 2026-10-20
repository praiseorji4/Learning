"""Evaluation harness: fixed-trial success rates, CIs, effect sizes."""
from manip.eval.stats import (
    bootstrap_diff_ci,
    cohens_h,
    fisher_exact_p,
    mcnemar_exact_p,
    newcombe_diff_ci,
    wilson_ci,
)
from manip.eval.trials import TrialLog, load_trials

__all__ = [
    "TrialLog",
    "bootstrap_diff_ci",
    "cohens_h",
    "fisher_exact_p",
    "load_trials",
    "mcnemar_exact_p",
    "newcombe_diff_ci",
    "wilson_ci",
]
