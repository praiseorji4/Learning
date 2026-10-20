import math

import pytest

from manip.eval import stats
from manip.eval.report import compare_table, main, summary_table
from manip.eval.trials import TrialLog, load_trials


def test_wilson_known_value():
    lo, hi = stats.wilson_ci(8, 10)
    assert lo == pytest.approx(0.4902, abs=1e-4)
    assert hi == pytest.approx(0.9433, abs=1e-4)


def test_wilson_edges():
    lo, hi = stats.wilson_ci(0, 10)
    assert lo == 0.0 and hi == pytest.approx(0.2775, abs=1e-4)
    lo, hi = stats.wilson_ci(10, 10)
    assert hi == 1.0 and lo == pytest.approx(0.7225, abs=1e-4)
    with pytest.raises(ValueError):
        stats.wilson_ci(0, 0)
    with pytest.raises(ValueError):
        stats.wilson_ci(11, 10)


def test_wilson_narrows_with_n():
    w20 = -math.fsum(stats.wilson_ci(16, 20)) + 2 * stats.wilson_ci(16, 20)[1]
    w100 = -math.fsum(stats.wilson_ci(80, 100)) + 2 * stats.wilson_ci(80, 100)[1]
    assert w100 < w20


def test_cohens_h():
    assert stats.cohens_h(0.5, 0.5) == 0.0
    assert stats.cohens_h(0.8, 0.5) == pytest.approx(0.6435, abs=1e-4)
    assert stats.cohens_h(0.5, 0.8) == pytest.approx(-0.6435, abs=1e-4)
    assert stats.describe_h(0.6435) == "medium"


def test_newcombe_contains_diff_and_bounded():
    d, lo, hi = stats.newcombe_diff_ci(18, 20, 10, 20)
    assert d == pytest.approx(0.4)
    assert -1 <= lo < d < hi <= 1
    assert lo > 0  # 18/20 vs 10/20 is a clear difference
    d, lo, hi = stats.newcombe_diff_ci(10, 20, 10, 20)
    assert lo < 0 < hi


def test_bootstrap_reproducible_and_brackets():
    a = [1] * 16 + [0] * 4
    b = [1] * 10 + [0] * 10
    r1 = stats.bootstrap_diff_ci(a, b, seed=1)
    r2 = stats.bootstrap_diff_ci(a, b, seed=1)
    assert r1 == r2
    d, lo, hi = r1
    assert d == pytest.approx(0.3)
    assert lo < d < hi
    dp, lop, hip = stats.bootstrap_diff_ci(a, b, seed=1, paired=True)
    assert dp == pytest.approx(0.3) and lop < dp < hip
    with pytest.raises(ValueError):
        stats.bootstrap_diff_ci(a, b[:5], paired=True)


def test_exact_tests():
    assert stats.fisher_exact_p(8, 10, 2, 10) == pytest.approx(0.0230, abs=1e-3)
    assert stats.fisher_exact_p(5, 10, 5, 10) == pytest.approx(1.0)
    # 6 discordant pairs all favouring A: p = 2 * 0.5**6
    a = [1] * 6 + [1, 0, 1, 0]
    b = [0] * 6 + [1, 0, 1, 0]
    assert stats.mcnemar_exact_p(a, b) == pytest.approx(2 * 0.5**6)
    assert stats.mcnemar_exact_p([1, 0], [1, 0]) == 1.0


def _write_log(path, policy, successes, env="real", task="pick"):
    log = TrialLog(path)
    for i, s in enumerate(successes):
        log.append(run_id=f"{policy}-r1", policy=policy, task=task, env=env, trial=i, success=s)


def test_triallog_roundtrip_and_validation(tmp_path):
    p = tmp_path / "t.csv"
    _write_log(p, "ACT", [1, 0, 1])
    rows = load_trials(p)
    assert [r["success"] for r in rows] == [1, 0, 1]
    assert rows[0]["false_action"] == 0
    with pytest.raises(ValueError):
        TrialLog(p).append(run_id="x", policy="x", task="x", env="lab", trial=0, success=1)


def test_report_tables(tmp_path, capsys):
    p = tmp_path / "t.csv"
    _write_log(p, "ACT", [1] * 16 + [0] * 4)
    _write_log(p, "SmolVLA", [1] * 10 + [0] * 10)
    rows = load_trials(p)
    s = summary_table(rows)
    assert "| ACT | pick | real | 20 | 16 | 0.80 |" in s
    c = compare_table(rows, "ACT", "SmolVLA")
    assert "paired/McNemar" in c and "+0.30" in c
    assert main([str(p), "--compare", "ACT", "SmolVLA"]) == 0
    assert "Cohen's h" in capsys.readouterr().out


def test_report_rejects_duplicate_trials(tmp_path):
    p = tmp_path / "t.csv"
    _write_log(p, "ACT", [1, 1])
    _write_log(p, "ACT", [0])  # trial 0 again
    with pytest.raises(ValueError, match="duplicate"):
        summary_table(load_trials(p))
