"""micro-ROS lesson 1: one node that counts. The board, the agent and the ROS graph, the serial link,
what setup() builds, loop() and the timer, a message's trip to ros2 topic echo, and the LED and beep signals.
Narrated (manip.anim.voice): each self.narrate() sentence is one voice clip and one caption.
"""
from manimlib import *

from manip.anim.voice import NarratedScene
from mr_shapes import card, code, label, link


class Flat(NarratedScene):
    zoom = 1.0
    look_at = (0.0, 0.0, 0.0)
    heading = ""

    def setup(self):
        super().setup()
        if self.heading:
            self.add(label(self.heading, 24, GREY_B).to_corner(UL, buff=0.35).fix_in_frame())


def both_ways(a, b, color):
    """A line with a tip at each end, from the right side of a to the left side of b (ManimGL has no DoubleArrow)."""
    line = Line(a.get_right(), b.get_left(), buff=0.15).set_stroke(color, 4)
    return line.add_tip(at_start=True).add_tip()


def machines():
    board = card("board", BLUE, 3.0, 1.8, sub="ESP32-S3, your program").move_to(LEFT * 4.6 + UP * 0.8)
    agent = card("agent", ORANGE, 3.0, 1.8, sub="micro_ros_agent, laptop").move_to(UP * 0.8)
    graph = card("ROS 2 graph", GREEN, 3.0, 1.8, sub="ros2 node list, topics").move_to(RIGHT * 4.6 + UP * 0.8)
    return board, agent, graph


class ThreeMachines(Flat):
    heading = "Lesson 1 · three machines"

    def construct(self):
        board, agent, graph = machines()
        self.narrate("Lesson 1 has three parts working together.")
        self.narrate("On the left is the board, an ESP32 running your program.", FadeIn(board, shift=RIGHT * 0.3))
        mem = label("a few hundred KB of memory", 20, GREY_B).next_to(board, DOWN, buff=0.25)
        self.narrate("It has only a few hundred kilobytes of working memory, far too little for a full ROS 2.",
                     FadeIn(mem))
        self.narrate("So the board runs a small micro-ROS client instead.")
        self.narrate("On the right is the ROS 2 graph on the laptop. It is every node and topic the ros2 commands "
                     "can see.", FadeIn(graph, shift=LEFT * 0.3))
        self.narrate("In the middle is the agent, a program on the laptop.", FadeIn(agent))
        a1 = both_ways(board, agent, BLUE)
        t1 = label("XRCE-DDS", 20, BLUE).next_to(a1, UP, buff=0.1)
        a2 = both_ways(agent, graph, GREEN)
        t2 = label("DDS", 20, GREEN).next_to(a2, UP, buff=0.1)
        self.narrate("The client speaks a compact protocol called XRCE-DDS with the agent.", GrowArrow(a1), FadeIn(t1))
        self.narrate("The agent speaks full DDS with the rest of ROS 2.", GrowArrow(a2), FadeIn(t2))
        node = card("/lesson1_hello", GREEN, 2.8, 0.8, size=22).next_to(graph, DOWN, buff=0.5)
        self.narrate("When the board creates a node, the agent creates it on the graph for the board.",
                     TransformFromCopy(board, node), run_time=1.4)
        self.narrate("When the board publishes, the agent passes the message on.",
                     ShowPassingFlash(a1.copy().set_stroke(YELLOW, 8)), ShowPassingFlash(a2.copy().set_stroke(YELLOW, 8)))
        cross = Cross(agent).set_stroke(RED, 6)
        self.narrate("Without the agent the board has no way onto the network, so nothing works until it runs.",
                     ShowCreation(cross))
        self.wait(0.5)


class SerialLink(Flat):
    heading = "Lesson 1 · the serial link"

    def construct(self):
        esp = card("ESP32-S3", BLUE, 2.6, 1.5, sub="UART0").move_to(LEFT * 5 + UP * 0.6)
        chip = card("CP2102", PURPLE, 2.4, 1.2, sub="USB to serial").move_to(LEFT * 1.3 + UP * 0.6)
        laptop = card("laptop", ORANGE, 2.8, 1.5, sub="/dev/ttyUSB0").move_to(RIGHT * 4.2 + UP * 0.6)
        self.narrate("The board and the agent talk over a USB cable.", FadeIn(esp), FadeIn(laptop))
        usb = Line(chip.get_right(), laptop.get_left(), buff=0.1).set_stroke(GREY_B, 6)
        self.narrate("On this board, the USB-C marked Serial goes into a small chip called the CP2102.",
                     FadeIn(chip), ShowCreation(usb))
        wires = VGroup(Line(esp.get_right() + UP * 0.15, chip.get_left() + UP * 0.15),
                       Line(esp.get_right() + DOWN * 0.15, chip.get_left() + DOWN * 0.15)).set_stroke(BLUE, 3)
        self.narrate("It turns USB into a plain serial line, a stream of bits on two wires.", ShowCreation(wires))
        self.narrate("That line ends at UART0, the ESP32's first serial port.", Indicate(esp))
        self.narrate("Linux shows the CP2102 as `/dev/ttyUSB0`.", Indicate(laptop))
        bits = VGroup(*[Dot(radius=0.06).set_color(YELLOW) for _ in range(8)])
        bits.arrange(RIGHT, buff=0.18).move_to(wires.get_left() + RIGHT * 0.1)
        self.play(LaggedStart(*[b.animate.move_to(wires.get_right() + LEFT * (0.1 + 0.24 * (7 - i)))
                                for i, b in enumerate(bits)], lag_ratio=0.1), run_time=1.5)
        self.play(FadeOut(bits), run_time=0.3)
        speed = VGroup(code(["Serial.begin(921600);"], 22), code(["micro_ros_agent serial -D /dev/ttyUSB0 -b 921600"], 20))
        speed.arrange(DOWN, buff=0.3).move_to(DOWN * 1.5)
        self.narrate("Each side times the bits by its own clock, so both must agree on the speed.")
        self.narrate("The board opens the port with `Serial.begin(921600)`, and the agent is started at the same "
                     "speed, 921600 bits per second.", FadeIn(speed))
        self.narrate("With different speeds, each side reads garbage and the agent never answers.",
                     Indicate(speed[1], color=RED))
        self.narrate("The line carries micro-ROS's own bytes, so the program cannot print text on it.",
                     FadeOut(speed))
        self.narrate("That is why the board talks to you with its LED and buzzer instead.")
        self.wait(0.5)


class SetupChain(Flat):
    heading = "Lesson 1 · what setup() builds"

    def construct(self):
        names = [("allocator", "how to get memory"), ("support", "the session with the agent"),
                 ("node", "lesson1_hello"), ("publisher", "hello_count, Int32"),
                 ("timer", "1 second, timer_cb"), ("executor", "calls what is due")]
        cards = VGroup(*[card(n, c, 1.85, 1.3, sub=s, size=22) for (n, s), c in
                         zip(names, [GREY_B, ORANGE, GREEN, TEAL, YELLOW, RED])])
        for c in cards:
            c[1][1].set_max_width(1.65)
        cards.arrange(RIGHT, buff=0.28).move_to(UP * 0.8)
        cards.set_max_width(13.2)
        arrows = VGroup(*[link(cards[i], cards[i + 1], GREY_B, 0.05) for i in range(5)])
        self.narrate("`setup` builds six things, and each one needs the one before it.")
        lines = ["The allocator says how to get memory.",
                 "The support is the session with the agent.",
                 "The node is your program's name on the graph, `lesson1_hello`.",
                 "The publisher is a topic name and a message type, `hello_count` carrying an `Int32`.",
                 "The timer is a period and a function to call, one second and `timer_cb`.",
                 "The executor calls that function when it is due, so the timer is added to it."]
        for i, text in enumerate(lines):
            anims = [FadeIn(cards[i], shift=UP * 0.2)] + ([GrowArrow(arrows[i - 1])] if i else [])
            self.narrate(text, *anims)
        req = label("each create call is a request the agent must answer", 22, ORANGE).move_to(DOWN * 1.1)
        self.narrate("Every create call is a request that the agent must answer.", FadeIn(req))
        self.narrate("So `setup` waits for the agent first, blinking the LED slowly.")
        check = code(["RCCHECK(rclc_node_init_default(&node, \"lesson1_hello\", \"\", &support));"], 20)
        check.move_to(DOWN * 2.0)
        self.narrate("Each call is wrapped in `RCCHECK`. If one fails, the board stops at once and blinks fast.",
                     FadeIn(check))
        led = Dot(radius=0.25).set_color(YELLOW).next_to(cards, UP, buff=0.4)
        self.narrate("When all six exist, the LED stays on.", FadeIn(led, scale=0.5))
        self.wait(0.5)


class LoopAndTimer(Flat):
    heading = "Lesson 1 · loop() and the timer"

    def construct(self):
        lp = code(["void loop() {", "  rclc_executor_spin_some(&executor, RCL_MS_TO_NS(10));", "}"], 22)
        lp.move_to(UP * 2.0)
        self.narrate("Then Arduino calls `loop`, again and again, as fast as it can.", FadeIn(lp))
        self.narrate("`loop` has one line. It lets the executor spin for up to 10 milliseconds.",
                     Indicate(lp.lines[1]))
        axis = NumberLine((0, 3.2, 0.5), width=11, include_numbers=False).move_to(DOWN * 0.3)
        secs = VGroup(*[label(f"{s} s", 20, GREY_B).next_to(axis.n2p(s), DOWN, buff=0.6) for s in range(4)])
        ticks = VGroup(*[Line(UP * 0.12, DOWN * 0.12).set_stroke(GREY_C, 1).move_to(axis.n2p(0.1 * k))
                         for k in range(32)])
        self.narrate("Most of the time nothing is due, and the executor returns straight away.",
                     ShowCreation(axis), FadeIn(secs), LaggedStartMap(ShowCreation, ticks, lag_ratio=0.03),
                     run_time=2.0)
        fires = VGroup(*[Line(UP * 0.5, DOWN * 0.5).set_stroke(YELLOW, 5).move_to(axis.n2p(s)) for s in (1, 2, 3)])
        self.narrate("Once a second, the timer is due.", LaggedStartMap(ShowCreation, fires, lag_ratio=0.4),
                     run_time=1.5)
        values = VGroup(*[label(f"data: {v}", 22, YELLOW, mono=True).next_to(fires[i], UP, buff=0.2)
                          for i, v in enumerate((0, 1, 2))])
        self.narrate("The executor calls `timer_cb`, which publishes the count and adds one.", FadeIn(values[0]))
        self.narrate("So the board sends 0, 1, 2 and so on, one number each second.",
                     FadeIn(values[1]), FadeIn(values[2]))
        self.narrate("The executor runs one callback at a time.")
        slow = Rectangle(width=axis.n2p(2.4)[0] - axis.n2p(1)[0], height=0.5).set_stroke(RED, 0).set_fill(RED, 0.35)
        slow.move_to((axis.n2p(1) + axis.n2p(2.4)) / 2)
        self.narrate("A slow callback, with a long `delay` inside, holds up everything, even the link to the agent.",
                     FadeIn(slow))
        self.wait(0.5)


class MessageTrip(Flat):
    heading = "Lesson 1 · one message's trip"

    def construct(self):
        board, agent, graph = machines()
        echo = card("ros2 topic echo", GREEN, 3.0, 1.0, size=22).next_to(graph, DOWN, buff=0.5)
        self.add(board, agent, graph)
        self.narrate("Follow one message from the board to your screen.")
        msg = code(["msg = { data: 3 }"], 22).next_to(board, DOWN, buff=0.4)
        self.narrate("`msg` starts as a struct in the board's memory, with `data` set to 3.", FadeIn(msg))
        bytes_ = VGroup(*[Square(0.35).set_stroke(YELLOW, 2).set_fill(YELLOW, 0.2) for _ in range(4)])
        bytes_.arrange(RIGHT, buff=0.06).move_to(msg)
        self.narrate("micro-ROS turns it into bytes. An `Int32` becomes four bytes.", ReplacementTransform(msg, bytes_))
        packet = SurroundingRectangle(bytes_, color=BLUE, buff=0.12)
        tag = label("from: /hello_count", 16, BLUE).next_to(packet, DOWN, buff=0.08)
        self.narrate("The client wraps them in a small packet that names the publisher.", ShowCreation(packet),
                     FadeIn(tag))
        parcel = VGroup(bytes_, packet, tag)
        self.narrate("It sends the packet down the serial line.",
                     parcel.animate.next_to(agent, DOWN, buff=0.4), run_time=1.5)
        self.narrate("The agent reads it from `/dev/ttyUSB0` and publishes the message on `/hello_count`.",
                     Indicate(agent), parcel.animate.next_to(graph, LEFT, buff=0.3).shift(DOWN * 1.3), run_time=1.5)
        out = code(["data: 3", "---"], 22).next_to(echo, DOWN, buff=0.3)
        self.narrate("The echo is subscribed to that topic, so it receives the message and prints data 3.",
                     FadeIn(echo), FadeOut(parcel), FadeIn(out))
        self.narrate("An echo only sees messages sent after it subscribes.")
        self.narrate("So the first number you see is the number of seconds since the board connected. It is not zero.")
        self.wait(0.5)


class Signals(Flat):
    heading = "Lesson 1 · reading the board"

    def construct(self):
        self.narrate("The board cannot print, so learn its signals.")
        rows = VGroup()
        specs = [("slow blink", "waiting for the agent", 0.5, BLUE),
                 ("short beep, steady light", "everything created, running", None, GREEN),
                 ("long beep, fast blink", "a set-up call failed", 0.1, RED)]
        for name, meaning, _, color in specs:
            led = Dot(radius=0.22).set_color(color)
            r = VGroup(led, label(name, 26, color), label(meaning, 24, GREY_A)).arrange(RIGHT, buff=0.5)
            rows.add(r)
        rows.arrange(DOWN, buff=0.6, aligned_edge=LEFT).move_to(UP * 0.6)
        lines = ["A slow blink means it is waiting for the agent.",
                 "A short beep and a steady light mean everything was created, and it is running.",
                 "A long beep and a fast blink mean a set-up call failed. Fix the cause, then press Reset."]
        for (name, meaning, period, color), r, text in zip(specs, rows, lines):
            self.narrate(text, FadeIn(r, shift=RIGHT * 0.2))
            if period:
                for _ in range(3 if period > 0.2 else 6):
                    self.play(r[0].animate.set_opacity(0.15), run_time=period / 2)
                    self.play(r[0].animate.set_opacity(1), run_time=period / 2)
        self.narrate("If the light blinks slowly forever, check the agent runs on the right port at the right speed.",
                     Indicate(rows[0]))
        self.narrate("Now read the lesson in depth, then build it and watch the numbers arrive.")
        self.wait(0.5)


SCENES_IN_ORDER = [ThreeMachines, SerialLink, SetupChain, LoopAndTimer, MessageTrip, Signals]
