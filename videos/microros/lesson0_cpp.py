"""micro-ROS lesson 0: the C++ the lessons use. From text to a running program, Arduino's hidden main,
variables as boxes and pointers as arrows, local and static, callbacks, and the RCCHECK macro.
Narrated (manip.anim.voice): each self.narrate() sentence is one voice clip and one caption.
"""
from manimlib import *

from manip.anim.voice import NarratedScene
from mr_shapes import card, code, label, link, memory_box


class Flat(NarratedScene):
    """A flat 2D scene: no zoom, camera on the origin, a small title in the corner."""
    zoom = 1.0
    look_at = (0.0, 0.0, 0.0)
    heading = ""

    def setup(self):
        super().setup()
        if self.heading:
            t = label(self.heading, 24, GREY_B).to_corner(UL, buff=0.35).fix_in_frame()
            self.add(t)


class TextToProgram(Flat):
    heading = "Lesson 0 · from text to a running program"

    def construct(self):
        src = code(['#include "lesson.h"', "#define LED 45", "", "int main() {", '  printf("hi");', "}"], 20)
        src.move_to(LEFT * 4.6 + UP * 0.6)
        self.narrate("A C++ program starts as text in a file.", FadeIn(src, shift=RIGHT * 0.3))
        stages = VGroup(card("preprocessor", BLUE, 2.6, 1.1, size=24),
                        card("compiler", GREEN, 2.6, 1.1, size=24),
                        card("linker", ORANGE, 2.6, 1.1, size=24))
        stages.arrange(DOWN, buff=0.45).move_to(RIGHT * 0.2 + UP * 0.6)
        prog = card("program", YELLOW, 2.4, 1.3, sub="the chip runs this", size=26).move_to(RIGHT * 4.8 + UP * 0.6)
        arrows = VGroup(link(src, stages[0]), *[Arrow(stages[i].get_bottom(), stages[i + 1].get_top(), buff=0.08)
                                                 for i in range(2)], link(stages[2], prog))
        self.narrate("Three tools turn that text into something the chip can run.",
                     LaggedStartMap(FadeIn, stages, lag_ratio=0.3), run_time=1.5)
        self.narrate("First the preprocessor. It handles every line that starts with a hash sign.",
                     GrowArrow(arrows[0]), Indicate(stages[0]), run_time=1.2)
        hl = SurroundingRectangle(VGroup(src.lines[0], src.lines[1]), color=BLUE, buff=0.06)
        self.narrate("`#include` pastes another file in. `#define` swaps a name for its text. "
                     "`#if` keeps lines or drops them.", ShowCreation(hl))
        self.narrate("Then the compiler turns each file into machine code. It stops at a mistake it cannot get past.",
                     GrowArrow(arrows[1]), Indicate(stages[1]), FadeOut(hl), run_time=1.2)
        self.narrate("Last, the linker joins the pieces into one program. Every name must be defined exactly once.",
                     GrowArrow(arrows[2]), Indicate(stages[2]), run_time=1.2)
        self.narrate("On the laptop, `g++` runs all three steps for you.", GrowArrow(arrows[3]), FadeIn(prog))
        board = label("PlatformIO: the same three steps, a compiler for the ESP32, then upload", 22, GREY_A)
        board.next_to(stages, DOWN, buff=0.5)
        self.narrate("For the board, PlatformIO runs the same three steps with a compiler for the ESP32, "
                     "then uploads the result.", FadeIn(board, shift=UP * 0.2))
        self.narrate("That is how one number in `lesson.h` chooses which lesson ends up on the board.")
        self.wait(0.5)


class HiddenMain(Flat):
    heading = "Lesson 0 · Arduino's hidden main"

    def construct(self):
        hidden = code(["int main() {", "  setup();", "  while (true) {", "    loop();", "  }", "}"], 24)
        hidden.move_to(LEFT * 3.3 + UP * 0.5)
        tag = label("the Arduino core writes this", 20, GREY_B).next_to(hidden, UP, buff=0.2)
        self.narrate("Every C++ program starts in a function called `main`.", FadeIn(hidden))
        self.narrate("In an Arduino program you never write `main`. The Arduino core has one already.", FadeIn(tag))
        yours = VGroup(card("setup()", BLUE, 3.0, 1.2, sub="runs once"), card("loop()", GREEN, 3.0, 1.2,
                                                                                  sub="runs again and again"))
        yours.arrange(DOWN, buff=0.7).move_to(RIGHT * 3.4 + UP * 0.5)
        a1 = Arrow(hidden.lines[1].get_right(), yours[0].get_left(), buff=0.2)
        a2 = Arrow(hidden.lines[3].get_right(), yours[1].get_left(), buff=0.2)
        self.narrate("It calls your `setup` once.", FadeIn(yours[0]), GrowArrow(a1), run_time=1.2)
        self.narrate("Then it calls your `loop`, again and again, for as long as the board has power.",
                     FadeIn(yours[1]), GrowArrow(a2), run_time=1.2)
        spin = Arc(0, 1.7 * PI, radius=0.45).add_tip().set_color(GREEN).next_to(yours[1], RIGHT, buff=0.2)
        self.play(ShowCreation(spin), Rotate(spin, -2 * PI, about_point=spin.get_center()), run_time=1.2)
        self.narrate("So `setup` is for building things once, and `loop` is for the work that repeats.",
                     Indicate(yours[0]), run_time=1.0)
        self.narrate("In lesson 1, `setup` creates the node, the publisher and the timer. "
                     "`loop` keeps the executor turning.", Indicate(yours[1]), run_time=1.0)
        self.narrate("The toy program in this lesson's task has the same shape. "
                     "Its `main` calls `setup` once and `loop` five hundred times.")
        self.wait(0.5)


class BoxesAndArrows(Flat):
    heading = "Lesson 0 · variables are boxes, pointers are arrows"

    def construct(self):
        row = VGroup(*[Square(0.9).set_stroke(GREY_C, 2) for _ in range(9)]).arrange(RIGHT, buff=0.08)
        row.move_to(UP * 1.6)
        addrs = VGroup(*[label(f"{1000 + 4 * i}", 16, GREY_B, mono=True).next_to(sq, DOWN, buff=0.18)
                         for i, sq in enumerate(row)])
        self.narrate("Memory is a long row of numbered boxes.", ShowCreation(row), run_time=1.5)
        self.narrate("Each box has a number, its address.", FadeIn(addrs))
        counter = memory_box("counter", "42", YELLOW, 0.9).move_to(row[2])
        counter.name.next_to(row[2], UP, buff=0.12)
        self.narrate("A variable is a box with a name. `int counter = 42` puts 42 in a box called counter.",
                     FadeIn(counter))
        amp = label("&counter  is  1008", 26, YELLOW, mono=True).move_to(DOWN * 0.3 + LEFT * 3)
        self.narrate("`&counter` means the address of counter. Here that is 1008.", Write(amp))
        p = memory_box("p", "1008", TEAL, 0.9).move_to(row[6])
        p.name.next_to(row[6], UP, buff=0.12)
        arrow = CurvedArrow(row[6].get_bottom() + DOWN * 0.45, row[2].get_bottom() + DOWN * 0.45,
                            angle=-TAU / 5).set_color(TEAL)
        self.narrate("A pointer is a box that holds an address. `int *p = &counter` stores 1008 in p.", FadeIn(p))
        self.narrate("Read it as an arrow from p to counter.", ShowCreation(arrow))
        star = label("*p  is  42", 26, TEAL, mono=True).move_to(DOWN * 0.3 + RIGHT * 3)
        self.narrate("`*p` follows the arrow and reads the box at the end. So `*p` is 42.", Write(star))
        new_val = label("7", 28, WHITE, mono=True).move_to(counter.value)
        self.narrate("Writing through the pointer changes the original. `*p = 7` puts 7 in counter.",
                     Transform(counter.value, new_val), Indicate(row[2]))
        call = code(["rclc_publisher_init_default(&pub, ...);"], 22).move_to(DOWN * 1.6)
        self.narrate("This is why micro-ROS calls take `&pub` or `&timer`.", FadeIn(call), FadeOut(amp), FadeOut(star))
        self.narrate("The function gets the address of your variable, and fills it in where it lives.")
        self.narrate("`NULL` is an address that points at nothing. Code checks for it before following the arrow.")
        self.wait(0.5)


class LocalAndStatic(Flat):
    heading = "Lesson 0 · where a variable lives"

    def construct(self):
        frame = card("a call to setup()", BLUE, 4.2, 2.4, size=24).move_to(LEFT * 3.2 + UP * 0.6)
        local = memory_box("node (local)", "...", BLUE, 2.4).move_to(frame[0].get_center() + DOWN * 0.3)
        frame[1].next_to(frame[0].get_top(), DOWN, buff=0.2)
        self.narrate("A local variable lives inside one call of a function.", FadeIn(frame), FadeIn(local))
        self.narrate("It is made when the call starts, and thrown away when the call returns.",
                     FadeOut(VGroup(frame, local), shift=DOWN * 0.3), run_time=1.4)
        self.play(FadeIn(VGroup(frame, local)), run_time=0.6)
        self.narrate("Call the function again and you get a fresh one, starting from the beginning.",
                     Indicate(local))
        self.play(FadeOut(VGroup(frame, local)), run_time=0.6)
        statics = VGroup(*[memory_box(n, "...", GREEN, 1.8) for n in ("node", "pub", "timer", "executor")])
        statics.arrange(RIGHT, buff=0.35).move_to(RIGHT * 1.6 + UP * 0.9)
        shelf = label("static, at file level: made once, kept until the program ends", 22, GREEN)
        shelf.next_to(statics, UP, buff=0.4)
        self.narrate("A `static` variable is made once, before `main` starts, and lives until the program ends.",
                     LaggedStartMap(FadeIn, statics, lag_ratio=0.2), FadeIn(shelf), run_time=1.5)
        self.narrate("That is why lesson 1 makes its node, publisher, timer and executor `static`.")
        exe = card("executor", ORANGE, 2.4, 1.0, size=24).move_to(DOWN * 1.5 + LEFT * 4.2)
        refs = VGroup(*[Arrow(exe.get_right(), s.get_bottom(), buff=0.12).set_color(ORANGE) for s in statics[:3]])
        self.narrate("The executor keeps their addresses, and uses them in every `loop`, "
                     "long after `setup` has returned.", FadeIn(exe), LaggedStartMap(GrowArrow, refs), run_time=1.5)
        gone = label("if they were local, these arrows would point at boxes that no longer exist", 20, RED)
        gone.move_to(DOWN * 2.5 + RIGHT * 1.2)
        self.narrate("If they were local to `setup`, those addresses would point at boxes that no longer exist.",
                     FadeIn(gone))
        self.wait(0.5)


class Callbacks(Flat):
    heading = "Lesson 0 · callbacks"

    def construct(self):
        fn = code(["void timer_cb(...) {", "  publish(count);", "  count++;", "}"], 24).move_to(LEFT * 3.6 + UP * 0.8)
        self.narrate("A function also lives at an address in memory.", FadeIn(fn))
        exe = card("executor", ORANGE, 3.0, 1.4, sub="calls what is due", size=28).move_to(RIGHT * 3.4 + UP * 0.8)
        hand = Arrow(fn.get_right(), exe.get_left(), buff=0.2).set_color(YELLOW)
        note = label("here is my number, call me when it's time", 20, YELLOW).next_to(hand, UP, buff=0.15)
        self.narrate("So you can hand a function to someone else, like giving them a phone number to call later.",
                     FadeIn(exe), GrowArrow(hand), FadeIn(note), run_time=1.3)
        self.narrate("A function handed over like this is called a callback.")
        self.narrate("In lesson 1, `setup` hands `timer_cb` to the timer, and the timer is added to the executor.")
        self.narrate("You never call `timer_cb` yourself.", FadeOut(note))
        clock = VGroup(Circle(radius=0.55).set_stroke(GREY_B, 3), Line(ORIGIN, UP * 0.45).set_stroke(WHITE, 4))
        clock.next_to(exe, DOWN, buff=0.4)
        self.narrate("Every time `loop` runs, the executor looks at the clock.", FadeIn(clock))
        back = Arrow(exe.get_left() + DOWN * 0.3, fn.get_right() + DOWN * 0.3, buff=0.2).set_color(ORANGE)
        for _ in range(2):
            self.play(Rotate(clock[1], -TAU, about_point=clock[0].get_center()), run_time=1.0)
            self.play(ShowPassingFlash(back.copy().set_stroke(ORANGE, 6), time_width=0.6),
                      Indicate(fn.lines[1]), run_time=0.8)
        self.narrate("When a second has passed, it calls the function it was given.", GrowArrow(back))
        self.narrate("`timer_cb` then publishes the count and adds one.", Indicate(fn.lines[1]), Indicate(fn.lines[2]))
        self.wait(0.5)


class Rccheck(Flat):
    heading = "Lesson 0 · the RCCHECK macro"

    def construct(self):
        self.narrate("Most micro-ROS calls return a number that says whether they worked.")
        ok = label("0 = RCL_RET_OK      anything else = an error code", 24, GREY_A, mono=True).move_to(UP * 2.2)
        self.narrate("Zero, called `RCL_RET_OK`, means success. Anything else is an error code.", FadeIn(ok))
        self.narrate("Checking every call by hand would bury the lesson in if statements.")
        use = code(["RCCHECK(rclc_node_init_default(&node, ...));"], 24).move_to(UP * 0.9)
        self.narrate("So the lessons use a macro called `RCCHECK`.", FadeIn(use))
        self.narrate("A macro is text that the preprocessor swaps in before the compiler sees the code.")
        expanded = code(["do {",
                         "  rcl_ret_t rc_ = (rclc_node_init_default(&node, ...));",
                         "  if (rc_ != RCL_RET_OK) error_loop(rc_);",
                         "} while (0);"], 22).move_to(DOWN * 0.9)
        self.narrate("It becomes this. Run the call once and keep the result. If it is not OK, go to `error_loop`.",
                     TransformFromCopy(use, expanded), run_time=1.6)
        self.play(Indicate(expanded.lines[2]), run_time=0.8)
        self.narrate("`error_loop` beeps and blinks the LED fast, forever, so you can see that set-up failed.")
        box = SurroundingRectangle(VGroup(expanded.lines[0], expanded.lines[3]), color=BLUE, buff=0.08)
        self.narrate("The `do` and the `while (0)` make the whole thing act like one statement.", ShowCreation(box))
        self.narrate("Now you have met every C++ idea that lesson 1 uses.", FadeOut(box))
        self.narrate("The page goes through each one with a small program you can build and run.")
        self.wait(0.5)


SCENES_IN_ORDER = [TextToProgram, HiddenMain, BoxesAndArrows, LocalAndStatic, Callbacks, Rccheck]
