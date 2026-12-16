# CS223A lessons — progress log

The tutor reads this at the start of every lesson to ask you 2 warm-up questions, and adds an entry at the end of each lesson. You can edit it too: add anything you want the tutor to revisit.

<!-- Entries below, newest last. Format:
## Lesson N — <title> (YYYY-MM-DD)
- Got right: …
- Got wrong: …
- Revisit: …
- Check questions: 1) … — my answer: … (correct/incorrect)  2) … — my answer: … (correct/incorrect)
-->

## Lesson 1 — Frames and the columns of a rotation matrix (2026-10-25)
- Got right: predicted all three of B's arrows after a 90° turn about z, signs included (green → (−1, 0, 0)); read single entries of the matrix (row i, column j = how far B's arrow j goes along A's arrow i); identity at 0°; lengths = 1 and dot products = 0 by hand, including a 45° length (0.71² + 0.71² = 1); predicted which assert fires for a flipped blue arrow, and read the traceback; both check questions fully correct.
- Got wrong: nothing in the final answers. Wrote products as "0.1" instead of "0·1" (reads as zero point one) — corrected.
- Revisit: the right-hand rule. Said they "never understood the curling/thumb stuff" and had avoided it. The three-finger version (thumb = x, index = y, middle = z) works for them; the clock method (looking down from blue's tip, red → green must be anticlockwise) has NOT landed after two tries. Rebuild it in Lesson 2 with an actual top-down view in the plot, not ASCII. Explain the app's Run/Stop: stopping from the app reports "stopped with an error" even when the script is fine.
- Check questions: 1) Read ᴬᵦR = [[1,0,0],[0,0,−1],[0,1,0]]: where B's arrows point, which A arrow is the axle, is it a real rotation? — my answer: red along A red, green along A blue, blue opposite A green; axle A's red; real rotation (right hand; y → z, z → −y) (correct)  2) B's red along A's blue, B's green along A's red: where is B's blue, and write ᴬᵦR — my answer: blue along +A green (by hand method); [[0,1,0],[0,0,1],[1,0,0]] (correct)
