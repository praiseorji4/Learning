"""Narration text: one clip and one caption per sentence, code spoken as words and shown as typewriter text."""
from manip.anim.voice_text import caption_tex, sentences, spoken


def test_a_narration_splits_into_sentences():
    assert sentences("A box holds a value. A pointer holds an address!  Where does it point?") == [
        "A box holds a value.", "A pointer holds an address!", "Where does it point?"]


def test_code_is_spoken_as_words():
    assert spoken("Call `RCCHECK(fn)` with `&pub`.") == "Call R C check, f n, with address of pub."
    assert spoken("`int *p = &counter` in `lesson.h`") == "int star p equals address of counter in lesson dot h"
    assert spoken("`/dev/ttyUSB0` and `ros2`") == "slash dev slash tty USB 0 and ross 2"
    assert spoken("Open it with `Serial.begin(921600)` in ROS 2.") == "Open it with Serial dot begin, 921600, in ross 2."
    assert spoken("The `rclc` executor") == "The R C L C executor"
    assert spoken("`m->data` and `#include`") == "m arrow data and hash include"


def test_code_is_shown_as_typewriter_text_with_latex_specials_escaped():
    tex = caption_tex("Take `&pub` and `#if LESSON == 1` in `my_node`.")
    assert r"\texttt{\&pub}" in tex and r"\texttt{\#if LESSON == 1}" in tex and r"\texttt{my\_node}" in tex
    assert caption_tex("50% of {it}") == r"50\% of \{it\}"
