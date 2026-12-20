"""Narration text for the narrated videos (manip.anim.voice), with no manimlib import so it can be tested alone.

A narration is written once, as the caption should read, with code between backticks:

    "The executor calls `timer_cb` when the timer is due."

sentences() cuts it into sentences: each becomes one voice clip and one caption, so they stay in step.
spoken() is what Piper reads: code turned into words ("timer cb", "R C L C", "m arrow data").
caption_tex() is what the screen shows: LaTeX text, code in typewriter type, special characters escaped.
"""
from __future__ import annotations

import re

_SENTENCE = re.compile(r"(?<=[.?!])\s+(?=[A-Z0-9`\"'(])")
_CODE = re.compile(r"`([^`]+)`")

# Code read aloud: applied in order to the text between backticks
_SAY = [
    (r"->", " arrow "),
    (r"::", " "),
    (r"_", " "),
    (r"&&", " and "),
    (r"&(?=\w)", " address of "),
    (r"&", " and "),
    (r"(?<=\w)\.(?=\w)", " dot "),
    (r"\bttyUSB(\d)", r"tty USB \1"),
    (r"\bros2\b", "ross 2"),
    (r"/", " slash "),
    (r"#", " hash "),
    (r"\(", ", "),
    (r"\)", ", "),
    (r"\bRCSOFTCHECK\b", "R C soft check"),
    (r"\bRCCHECK\b", "R C check"),
    (r"\brclc\b", "R C L C"),
    (r"\brcl\b", "R C L"),
    (r"\brmw\b", "R M W"),
    (r"\bfn\b", "f n"),
    (r"\bmsg\b", "message"),
    (r"\bpub\b", "pub"),
    (r"\bcpp\b", "C P P"),
    (r"\bg\+\+", "G plus plus"),
    (r"\bC\+\+", "C plus plus"),
    (r"==", " equals "),
    (r"!=", " is not "),
    (r"=", " equals "),
    (r"\*", " star "),
    (r";", ""),
]

_TEX_SPECIAL = {
    "\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_",
    "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}",
}


def sentences(text: str) -> list[str]:
    """The narration cut into sentences, each one clip and one caption."""
    return [s.strip() for s in _SENTENCE.split(" ".join(text.split())) if s.strip()]


def _say_code(code: str) -> str:
    out = code
    for pat, rep in _SAY:
        out = re.sub(pat, rep, out)
    return out


def spoken(text: str) -> str:
    """What the voice reads: code between backticks turned into words, tidy spaces and commas."""
    out = _CODE.sub(lambda m: _say_code(m.group(1)), text)
    out = re.sub(r"\bC\+\+", "C plus plus", out)
    out = re.sub(r"\bROS 2\b", "ross 2", out)
    out = re.sub(r"\s+", " ", out)
    out = re.sub(r"\s+([,.?!])", r"\1", out)
    out = re.sub(r",\s*,", ",", out)
    out = re.sub(r",([.?!])", r"\1", out)
    return out.strip()


def _escape(s: str) -> str:
    return "".join(_TEX_SPECIAL.get(ch, ch) for ch in s)


def caption_tex(text: str) -> str:
    """What the caption shows: LaTeX text, code between backticks in typewriter type."""
    parts, last = [], 0
    for m in _CODE.finditer(text):
        parts.append(_escape(text[last:m.start()]))
        parts.append(r"\texttt{" + _escape(m.group(1)) + "}")
        last = m.end()
    parts.append(_escape(text[last:]))
    return "".join(parts)
