"""Turn numbers into tidy text for on-screen matrices. Plain Python: no manimlib here."""
from __future__ import annotations


def clean(x: float, digits: int = 2) -> float:
    """Round x to `digits` places, and turn -0.0 into 0.0.

    Rounding first matters: cos(90°) comes out as 6.1e-17, not 0, and would print as "0.00"
    but -6.1e-17 would print as "-0.00", which looks like a different number.
    """
    v = round(float(x), digits)
    # -0.0 == 0.0 is True in Python, so this replaces both with a plain 0.0
    return 0.0 if v == 0 else v


def fmt_num(x: float, digits: int = 2) -> str:
    """x as text with exactly `digits` decimals, never "-0.00"."""
    return f"{clean(x, digits):.{digits}f}"


def reading_time(text: str, wpm: float = 170.0, minimum: float = 1.6) -> float:
    """Seconds to leave a caption on screen: about 170 words a minute (a calm subtitle pace), plus a beat.

    LaTeX commands and $ signs don't count as words; each maths group counts as one.
    """
    import re

    text = re.sub(r"\$[^$]*\$", " M ", text)          # a formula reads like one word
    text = re.sub(r"\\[A-Za-z]+|[{}\\^_]", " ", text)  # leftover LaTeX markup
    words = len(text.split())
    return max(minimum, round(words * 60.0 / wpm + 0.6, 2))


def matrix_tex(R, digits: int = 2) -> str:
    r"""A matrix as LaTeX, e.g. \begin{bmatrix} 1.00 & 0.00 \\ 0.00 & 1.00 \end{bmatrix}.

    `R` is anything you can loop over row by row: a list of lists or a numpy array.
    """
    rows = [" & ".join(fmt_num(v, digits) for v in row) for row in R]
    return r"\begin{bmatrix}" + r" \\ ".join(rows) + r"\end{bmatrix}"
