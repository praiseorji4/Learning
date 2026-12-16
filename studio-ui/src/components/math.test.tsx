import { render } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { Markdown, normaliseMath } from "./Markdown";
// Verbatim from the tutor's Lesson 1 · Step 4 answer that rendered as red raw LaTeX.
import REAL from "./__fixtures__/step4-real.md?raw";

function renderMd(text: string) {
  return render(
    <MemoryRouter>
      <Markdown text={text} />
    </MemoryRouter>,
  ).container;
}

describe("display math from the tutor", () => {
  it("renders the real Step 4 answer: every equation typeset, no raw LaTeX left over", () => {
    const c = renderMd(REAL);
    expect(c.querySelectorAll(".katex-display")).toHaveLength(3);
    expect(c.querySelector(".katex-error")).toBeNull();
    // (the LaTeX source survives only inside KaTeX's hidden MathML annotation)
    const visible = [...c.querySelectorAll("p")].map((p) => p.textContent).join("\n");
    expect(visible).not.toMatch(/\$\$|\\begin/);
    expect(c.textContent).toContain("This grid is the rotation matrix from the slides.");
  });

  it("puts $$ on their own lines", () => {
    expect(normaliseMath("$$x = 1$$")).toBe("$$\nx = 1\n$$\n");
    expect(normaliseMath("so $$x$$ then")).toContain("\n\n$$\nx\n$$\n then");
  });

  it("keeps display math inside a lesson box", () => {
    const c = renderMd("> [!SYMBOLS]\n> The matrix is\n> $$R = \\begin{bmatrix} 0 & -1 \\\\ 1 & 0 \\end{bmatrix}$$\n> and that's it.");
    const box = c.querySelector('aside[data-box="SYMBOLS"]')!;
    expect(box.querySelector(".katex-display")).not.toBeNull();
    expect(box.textContent).toContain("and that's it.");
  });

  it("leaves code and matrix row spacing alone", () => {
    expect(normaliseMath("`$$not math$$`")).toBe("`$$not math$$`");
    expect(normaliseMath("$a \\\\[4pt] b$")).toBe("$a \\\\[4pt] b$");
    expect(normaliseMath("\\(x\\) and \\[y\\]")).toBe("$x$ and \n\n$$\ny\n$$\n");
  });
});
