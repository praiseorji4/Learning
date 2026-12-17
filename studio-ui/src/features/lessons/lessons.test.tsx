import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { Markdown } from "@/components/Markdown";
import { col, fmtCell, frameR, mul, parseFigure, rot, transpose } from "./framesSpec";
import { currentStep } from "./LessonView";
import { ReadingChip } from "./LessonsPage";

describe("frames figure maths", () => {
  it("columns of Rz(90) are B's axes in A", () => {
    const R = rot("z", 90);
    expect(col(R, 0)).toEqual([0, 1, 0]); // x_B points along y_A
    expect(col(R, 1)).toEqual([-1, 0, 0]); // y_B points along −x_A
    expect(col(R, 2)).toEqual([0, 0, 1]);
  });

  it("rotate steps are about the frame's own axes, applied in order", () => {
    const R = frameR({ name: "B", rotate: [["z", 90], ["x", 90]] });
    expect(R).toEqual(mul(rot("z", 90), rot("x", 90)));
    expect(mul(transpose(R), R)).toEqual([[1, 0, 0], [0, 1, 0], [0, 0, 1]]);
  });

  it("slider adds a final turn about the chosen axis", () => {
    expect(frameR({ name: "B" }, { axis: "z", value: 90 })).toEqual(rot("z", 90));
  });

  it("formats cells for reading", () => {
    expect(fmtCell(-1e-17)).toBe("0");
    expect(fmtCell(Math.SQRT1_2)).toBe("0.71");
    expect(fmtCell(-1)).toBe("−1");
  });

  it("explains malformed figures instead of crashing", () => {
    expect(() => parseFigure("{not json")).toThrow(/could not be read/);
    expect(() => parseFigure('{"frames": []}')).toThrow(/non-empty/);
    expect(() => parseFigure('{"frames": [{"name": "A", "rotate": [["w", 9]]}]}')).toThrow(/rotate/);
    expect(() => parseFigure('{"frames": [{"name": "A"}], "showMatrix": "B"}')).toThrow(/unknown frame/);
    expect(parseFigure('{"frames": [{"name": "A"}, {"name": "B", "rotate": [["z", 90]]}]}').frames).toHaveLength(2);
  });
});

describe("lesson boxes in markdown", () => {
  it("turns > [!PREDICT] blockquotes into labelled boxes, keeping the title and body", () => {
    const { container } = render(
      <MemoryRouter>
        <Markdown text={"> [!PREDICT] Where does it point?\n> Answer before we run anything.\n\n> plain quote"} />
      </MemoryRouter>,
    );
    const box = container.querySelector('aside[data-box="PREDICT"]')!;
    expect(box).toBeTruthy();
    expect(box.textContent).toContain("Your turn — predict");
    expect(box.textContent).toContain("Where does it point?");
    expect(box.textContent).toContain("Answer before we run anything.");
    expect(box.textContent).not.toContain("[!PREDICT]");
    expect(container.querySelector("blockquote")?.textContent).toContain("plain quote");
  });

  it("shows a placeholder for a half-streamed figure", () => {
    render(
      <MemoryRouter>
        <Markdown text={'```frames\n{"frames": [{"na'} streaming />
      </MemoryRouter>,
    );
    expect(screen.getByText("Drawing the figure…")).toBeInTheDocument();
  });
});

describe("step tracker", () => {
  it("finds the furthest step reached", () => {
    expect(currentStep(["## Step 1 · Picture …", "## Step 2 · Predict …"])).toBe(2);
    expect(currentStep(["no steps yet"])).toBe(0);
  });
});

describe("reading chips on the lesson list", () => {
  it("opens a web reading in a new tab, not the PDF reader", () => {
    render(
      <MemoryRouter>
        <ReadingChip r={{ label: "MuJoCo Overview", id: "mj-overview", url: "https://mujoco.readthedocs.io/en/stable/overview.html" }} />
      </MemoryRouter>,
    );
    const a = screen.getByRole("link", { name: /MuJoCo Overview/ });
    expect(a.getAttribute("href")).toBe("https://mujoco.readthedocs.io/en/stable/overview.html");
    expect(a.getAttribute("target")).toBe("_blank");
    expect(a.getAttribute("rel")).toContain("noopener");
  });

  it("still sends a book reading to the reader", () => {
    render(
      <MemoryRouter>
        <ReadingChip r={{ book: "mr", ref: "2", label: "Modern Robotics ch. 2" }} />
      </MemoryRouter>,
    );
    expect(screen.getByRole("link", { name: /Modern Robotics/ }).getAttribute("href")).toBe("/read/mr?page=1");
  });

  it("refuses a non-https web reading", () => {
    render(
      <MemoryRouter>
        <ReadingChip r={{ label: "Bad", url: "javascript:alert(1)" }} />
      </MemoryRouter>,
    );
    expect(screen.queryByRole("link")).toBeNull();
  });
});
