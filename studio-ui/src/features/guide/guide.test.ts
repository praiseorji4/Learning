import { slug, splitGuide } from "./GuidePage";

describe("splitGuide", () => {
  it("splits at #, ## and ### headings and makes stable anchor ids", () => {
    const md = "# Guide\n\nintro\n\n## 1. Start here\n\nrun it\n\n### …do a CS223A lesson\n\nsteps\n";
    const s = splitGuide(md);
    expect(s.map((x) => [x.level, x.title])).toEqual([
      [1, "Guide"],
      [2, "1. Start here"],
      [3, "…do a CS223A lesson"],
    ]);
    expect(s[1].id).toBe("1-start-here");
    expect(s[2].id).toBe("do-a-cs223a-lesson");
    expect(s[1].body).toContain("run it");
  });

  it("ignores # lines inside fenced code blocks", () => {
    const s = splitGuide("## A\n\n```bash\n# not a heading\n```\n\n## B\n");
    expect(s.map((x) => x.title)).toEqual(["A", "B"]);
    expect(s[0].body).toContain("# not a heading");
  });

  it("drops --- rules (the page draws its own separators) but keeps table rows", () => {
    const s = splitGuide("## A\n\ntext\n\n---\n\n| a | b |\n|---|---|\n| 1 | 2 |\n");
    expect(s[0].body).not.toMatch(/^---$/m);
    expect(s[0].body).toContain("|---|---|");
  });

  it("slugs match the guide's in-page links", () => {
    expect(slug("5. Week 1, day by day")).toBe("5-week-1-day-by-day");
  });
});
