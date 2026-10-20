from pathlib import Path

from manip.v100.preflight import main, scan

REPO = Path(__file__).resolve().parents[1]


def _sev(findings):
    return sorted((f.rule, f.severity) for f in findings)


def test_shared_v100_config_is_clean():
    assert [f for f in scan([REPO / "configs"]) if f.severity != "INFO"] == []
    assert main([str(REPO / "configs")]) == 0


def test_bad_yaml_flags_errors(tmp_path):
    cfg = tmp_path / "train.yaml"
    cfg.write_text(
        "bf16: true\n"
        "attn_implementation: flash_attention_2\n"
        "mixed_precision: 'bf16'\n"
        "# bf16: true   <- comments are ignored\n"
        "fp16: true\n"
        "bf16: false\n"
    )
    assert _sev(scan([cfg])) == [("bf16", "ERROR"), ("bf16", "ERROR"), ("fa2", "ERROR")]
    assert main([str(tmp_path)]) == 1


def test_launch_script_flags(tmp_path):
    sh = tmp_path / "train.sh"
    sh.write_text("accelerate launch --mixed_precision=bf16 train.py --bf16\n")
    assert _sev(scan([sh])) == [("bf16", "ERROR")]


def test_python_is_review_unless_strict(tmp_path):
    py = tmp_path / "model.py"
    py.write_text(
        "import torch\n"
        "x = torch.zeros(2, dtype=torch.bfloat16)\n"
        "from flash_attn import flash_attn_func\n"
        "y = torch.zeros(2, dtype=torch.bfloat16)  # preflight: ok - only on A100 branch\n"
    )
    assert _sev(scan([py])) == [("bf16", "REVIEW"), ("fa2", "REVIEW")]
    assert _sev(scan([py], strict=True)) == [("bf16", "ERROR"), ("fa2", "ERROR")]
    assert main([str(py)]) == 0
    assert main([str(py), "--strict"]) == 1


def test_requirements_flash_attn_is_error(tmp_path):
    req = tmp_path / "requirements.txt"
    req.write_text("torch>=2.3\nflash-attn==2.6.3\n")
    assert _sev(scan([req])) == [("fa2", "ERROR")]
