import { ABOUT, STEP_HELP } from "./LessonsPage";

// The steps of every track in src/studio/services/tracks.py, so a new track never shows another step's help.
const TRACK_STEPS: Record<string, string[]> = {
  cs223a: ["Picture", "Predict", "Run", "Symbols", "Check", "Break it", "Questions"],
  manim: ["Picture", "Predict", "Run", "Source", "Check", "Break it", "Questions"],
  mujoco: ["Picture", "Predict", "Run", "Docs", "Check", "Break it", "Questions"],
  cyberwave: ["Picture", "Predict", "Run", "Docs", "Check", "Break it", "Questions"],
  microros: ["Guess", "Do", "Answer", "What stuck"],
  papers: ["Why here", "Predict", "Read", "Explain", "Check", "Implement", "Questions"],
};

describe("lesson tracks", () => {
  it("every step of every track has its own help line", () => {
    for (const steps of Object.values(TRACK_STEPS)) for (const s of steps) expect(STEP_HELP[s], s).toBeDefined();
  });
  it("every track has an intro", () => {
    for (const t of Object.keys(TRACK_STEPS)) expect(ABOUT[t], t).toBeDefined();
  });
});
