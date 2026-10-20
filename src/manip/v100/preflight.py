"""V100 preflight: run on every repo/config dir before launching a job on the V100.

    python -m manip.v100.preflight path/to/repo_or_config [more paths] [--gpu] [--strict]

The V100 is compute capability 7.0:
  * no native bf16 -> use fp16 autocast + GradScaler (bf16 either errors or is emulated and slow)
  * no FlashAttention 2 (needs sm_80+) -> use torch SDPA (mem-efficient kernel) or eager attention
  * no TF32 -> `allow_tf32` flags are harmless but do nothing

Findings in config/launch files (yaml/json/toml/cfg/sh) are ERRORS (exit 1).
Findings in source (.py) are REVIEW items: code often *supports* bf16/FA2 behind a flag,
so check that the path you run does not take that branch. --strict makes them errors too.
Silence a reviewed line by appending `preflight: ok` in a comment on that line.
"""
from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

CONFIG_EXT = {".yaml", ".yml", ".json", ".toml", ".cfg", ".ini", ".sh", ".env"}
CODE_EXT = {".py"}
SKIP_DIRS = {".git", ".venv", "venv", "__pycache__", "node_modules", "site-packages", ".tox", "build", "dist"}

_TRUE = r"""["']?(?:true|True|TRUE|1|yes)["']?"""
RULES: list[tuple[str, re.Pattern[str], str]] = [
    ("bf16", re.compile(rf"""\bbf16["']?\s*[:=]\s*{_TRUE}"""), "bf16 enabled; use fp16 AMP on V100"),
    ("bf16", re.compile(r"--bf16\b(?!\s*(?:=\s*)?(?:false|False|0)\b)"), "--bf16 flag; use --fp16"),
    ("bf16", re.compile(r"""(?:mixed_precision|precision|dtype|torch_dtype|amp_dtype)["']?\s*[:=]\s*["']?(?:bf16|bfloat16|bf16-mixed|torch\.bfloat16)"""), "bf16 dtype/precision; use float16"),
    ("bf16", re.compile(r"\btorch\.bfloat16\b"), "torch.bfloat16 used; V100 has no native bf16"),
    ("fa2", re.compile(r"""flash_attention_2"""), "FlashAttention 2 requested; use attn_implementation='sdpa' or 'eager'"),
    ("fa2", re.compile(r"""\b(?:import\s+flash_attn|from\s+flash_attn\b)"""), "flash_attn import; FA2 does not support sm_70"),
    ("fa2", re.compile(rf"""\b(?:use_flash_attn(?:ention)?(?:_2)?|flash_attn)["']?\s*[:=]\s*{_TRUE}"""), "flash attention enabled"),
    ("fa2", re.compile(r"""\bflash-attn\b"""), "flash-attn dependency; will not build/run on sm_70"),
    ("tf32", re.compile(r"\ballow_tf32\b|\btf32[\"']?\s*[:=]\s*" + _TRUE), "TF32 has no effect on V100 (informational)"),
]
SEVERITY_INFO = {"tf32"}


@dataclass(frozen=True)
class Finding:
    path: Path
    line: int
    rule: str
    severity: str  # ERROR | REVIEW | INFO
    message: str
    text: str

    def __str__(self) -> str:
        return f"{self.severity:6} {self.path}:{self.line}: [{self.rule}] {self.message}\n        {self.text.strip()[:160]}"


def _is_comment(line: str, ext: str) -> bool:
    s = line.lstrip()
    if ext in {".py", ".yaml", ".yml", ".toml", ".cfg", ".ini", ".sh", ".env"}:
        return s.startswith("#")
    return False


def _iter_files(paths: list[Path]):
    for p in paths:
        if p.is_file():
            yield p
            continue
        for f in p.rglob("*"):
            if f.is_file() and not (set(f.parts) & SKIP_DIRS) and f.suffix in CONFIG_EXT | CODE_EXT | {".txt"}:
                yield f


def scan(paths: list[str | Path], strict: bool = False) -> list[Finding]:
    findings: list[Finding] = []
    for f in _iter_files([Path(p) for p in paths]):
        ext = f.suffix
        is_req = f.name.startswith("requirements") or f.name == "pyproject.toml" or f.name == "setup.py"
        try:
            lines = f.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for i, line in enumerate(lines, 1):
            if _is_comment(line, ext) or "preflight: ok" in line:
                continue
            for rule, pat, msg in RULES:
                if not pat.search(line):
                    continue
                if rule in SEVERITY_INFO:
                    sev = "INFO"
                elif ext in CODE_EXT and not is_req and not strict:
                    sev = "REVIEW"
                else:
                    sev = "ERROR"
                findings.append(Finding(f, i, rule, sev, msg, line))
                break
    return findings


def gpu_report() -> list[str]:
    try:
        import torch
    except ImportError:
        return ["torch not installed - GPU checks skipped"]
    if not torch.cuda.is_available():
        return ["CUDA not available - GPU checks skipped"]
    out = []
    for i in range(torch.cuda.device_count()):
        name = torch.cuda.get_device_name(i)
        cap = torch.cuda.get_device_capability(i)
        mem = torch.cuda.get_device_properties(i).total_memory / 2**30
        out.append(f"GPU{i}: {name}, sm_{cap[0]}{cap[1]}, {mem:.1f} GiB")
        if cap < (8, 0):
            out.append("  -> pre-Ampere: fp16 AMP + GradScaler, attn_implementation='sdpa'|'eager', no FA2, no TF32")
            out.append(f"  -> torch.cuda.is_bf16_supported() = {torch.cuda.is_bf16_supported()} (emulated if True; do not use)")
    out.append(f"torch {torch.__version__}, CUDA {torch.version.cuda}")
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--strict", action="store_true", help="treat findings in .py files as errors")
    ap.add_argument("--gpu", action="store_true", help="also report the local GPU's capability via torch")
    args = ap.parse_args(argv)

    findings = scan(args.paths, strict=args.strict)
    for f in findings:
        print(f)
    n_err = sum(f.severity == "ERROR" for f in findings)
    n_rev = sum(f.severity == "REVIEW" for f in findings)
    if args.gpu:
        print("\n".join(gpu_report()))
    print(f"\npreflight: {n_err} error(s), {n_rev} review item(s), {len(findings) - n_err - n_rev} info")
    return 1 if n_err else 0


if __name__ == "__main__":
    sys.exit(main())
