// The ```manim block the tutor writes to show a ManimGL scene in a lesson:
//   ```manim
//   {"file": "lesson_02_elementary_rotations.py", "scene": "TurnAboutZ", "caption": "…"}
//   ```
// `file` is relative to the lesson folder (the markdown's baseDir); a leading "/" means the repo root.

export interface ManimSpec {
  file: string;
  scene: string;
  caption?: string;
  quality?: "low" | "medium";
}

export const VIDEO_EXT = /\.(mp4|webm|mov)$/i;
const SCENE = /^[A-Za-z_]\w*$/;

/** Parse and check a manim block; throws an Error that says what is wrong in plain words. */
export function parseManimBlock(source: string): ManimSpec {
  let d: any;
  try {
    d = JSON.parse(source);
  } catch {
    throw new Error("The animation block could not be read (it must be JSON with double quotes).");
  }
  if (!d || typeof d !== "object") throw new Error("The animation block must be a JSON object.");
  if (typeof d.file !== "string" || !d.file.endsWith(".py")) throw new Error('The animation block needs "file": the lesson .py file.');
  if (d.file.includes("..") || d.file.includes(":") || d.file.includes("\\")) throw new Error(`"${d.file}" isn't a lesson file path.`);
  if (typeof d.scene !== "string" || !SCENE.test(d.scene)) throw new Error('The animation block needs "scene": the scene class name.');
  if (d.quality !== undefined && d.quality !== "low" && d.quality !== "medium") throw new Error('"quality" must be "low" or "medium".');
  return { file: d.file, scene: d.scene, caption: typeof d.caption === "string" ? d.caption : undefined, quality: d.quality };
}

/** The repo-relative path of a file named in lesson markdown. */
export function repoPath(file: string, baseDir?: string): string {
  if (file.startsWith("/")) return file.slice(1);
  if (!baseDir) return file;
  return `${baseDir.replace(/\/+$/, "")}/${file.replace(/^\.\//, "")}`;
}
