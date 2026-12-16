// The ```frames figure language the tutor writes in lessons: parsing, validation and rotation maths.
//
// {
//   "title": "B is A turned 90° about z",          optional
//   "caption": "Drag to look around.",              optional
//   "view": "iso" | "top" | "front" | "side",       default "iso"
//   "frames": [                                     the first frame is the reference (drawn faded)
//     {"name": "A"},
//     {"name": "B", "rotate": [["z", 90]], "origin": [0, 0, 0], "mystery": true}
//   ],
//   "vectors": [{"to": [1, 1, 0], "label": "P", "frame": "A", "from": [0, 0, 0]}],
//   "slider": {"frame": "B", "axis": "z", "min": -180, "max": 180, "value": 90, "label": "Turn B about z"},
//   "showMatrix": "B"                               shows the reference-from-B rotation matrix live
// }
// "rotate" steps turn the frame about its OWN current axes, in order (R = R1 · R2 · …).
// "R" (3×3, columns = the frame's axes in world coordinates) may be given instead of "rotate".
// "mystery": true hides that frame's axis labels behind a Reveal button (for prediction steps).

export type Mat3 = number[][];
export type Axis = "x" | "y" | "z";

export interface FrameSpec {
  name: string;
  rotate?: [Axis, number][];
  R?: Mat3;
  origin?: [number, number, number];
  mystery?: boolean;
}

export interface VectorSpec {
  to: [number, number, number];
  from?: [number, number, number];
  label?: string;
  frame?: string;
}

export interface SliderSpec {
  frame: string;
  axis: Axis;
  min?: number;
  max?: number;
  value?: number;
  label?: string;
}

export interface FiguresSpec {
  title?: string;
  caption?: string;
  view?: "iso" | "top" | "front" | "side";
  frames: FrameSpec[];
  vectors?: VectorSpec[];
  slider?: SliderSpec;
  showMatrix?: string;
}

const deg = (d: number) => (d * Math.PI) / 180;
const clean = (v: number) => (Math.abs(v) < 1e-12 ? 0 : v);

export function rot(axis: Axis, d: number): Mat3 {
  const c = Math.cos(deg(d)),
    s = Math.sin(deg(d));
  const R =
    axis === "x" ? [[1, 0, 0], [0, c, -s], [0, s, c]] : axis === "y" ? [[c, 0, s], [0, 1, 0], [-s, 0, c]] : [[c, -s, 0], [s, c, 0], [0, 0, 1]];
  return R.map((r) => r.map(clean));
}

export function mul(A: Mat3, B: Mat3): Mat3 {
  return A.map((_, i) => [0, 1, 2].map((j) => clean(A[i][0] * B[0][j] + A[i][1] * B[1][j] + A[i][2] * B[2][j])));
}

export function transpose(A: Mat3): Mat3 {
  return [0, 1, 2].map((i) => [0, 1, 2].map((j) => A[j][i]));
}

export const I3: Mat3 = [[1, 0, 0], [0, 1, 0], [0, 0, 1]];

/** Orientation of a frame in world coordinates, with an optional extra slider turn about its own axis. */
export function frameR(f: FrameSpec, extra?: { axis: Axis; value: number }): Mat3 {
  let R = f.R ? f.R.map((r) => [...r]) : I3;
  for (const [ax, d] of f.rotate ?? []) R = mul(R, rot(ax, d));
  if (extra) R = mul(R, rot(extra.axis, extra.value));
  return R;
}

/** Column j of R: the frame's j-th axis written in world coordinates. */
export function col(R: Mat3, j: number): [number, number, number] {
  return [R[0][j], R[1][j], R[2][j]];
}

export function matVec(R: Mat3, v: number[]): [number, number, number] {
  return [0, 1, 2].map((i) => clean(R[i][0] * v[0] + R[i][1] * v[1] + R[i][2] * v[2])) as [number, number, number];
}

function isVec3(v: unknown): v is [number, number, number] {
  return Array.isArray(v) && v.length === 3 && v.every((x) => typeof x === "number" && Number.isFinite(x));
}

/** Parse the tutor's JSON; throws an Error with a readable message on anything malformed. */
export function parseFigure(src: string): FiguresSpec {
  let raw: any;
  try {
    raw = JSON.parse(src);
  } catch (e) {
    throw new Error(`The figure's JSON could not be read (${(e as Error).message}).`);
  }
  if (!raw || !Array.isArray(raw.frames) || raw.frames.length === 0) throw new Error('A figure needs a non-empty "frames" list.');
  const names = new Set<string>();
  for (const f of raw.frames) {
    if (typeof f?.name !== "string" || !f.name) throw new Error("Every frame needs a name.");
    names.add(f.name);
    if (f.rotate && !(Array.isArray(f.rotate) && f.rotate.every((r: any) => Array.isArray(r) && ["x", "y", "z"].includes(r[0]) && typeof r[1] === "number")))
      throw new Error(`Frame ${f.name}: "rotate" must look like [["z", 90], ["x", -30]].`);
    if (f.R && !(Array.isArray(f.R) && f.R.length === 3 && f.R.every(isVec3))) throw new Error(`Frame ${f.name}: "R" must be a 3×3 list of numbers.`);
    if (f.origin && !isVec3(f.origin)) throw new Error(`Frame ${f.name}: "origin" must be [x, y, z].`);
  }
  for (const v of raw.vectors ?? []) {
    if (!isVec3(v?.to)) throw new Error('Every vector needs "to": [x, y, z].');
    if (v.from && !isVec3(v.from)) throw new Error('A vector\'s "from" must be [x, y, z].');
    if (v.frame && !names.has(v.frame)) throw new Error(`Vector ${v.label ?? ""} refers to unknown frame ${v.frame}.`);
  }
  if (raw.slider) {
    if (!names.has(raw.slider.frame) || !["x", "y", "z"].includes(raw.slider.axis)) throw new Error('"slider" needs an existing "frame" and an "axis" of x, y or z.');
  }
  if (raw.showMatrix && !names.has(raw.showMatrix)) throw new Error(`"showMatrix" names unknown frame ${raw.showMatrix}.`);
  if (raw.view && !["iso", "top", "front", "side"].includes(raw.view)) throw new Error('"view" is one of iso, top, front, side.');
  return raw as FiguresSpec;
}

/** Pretty number for matrix cells: 0.71 not 0.7071067; −0 shown as 0. */
export function fmtCell(v: number) {
  const r = Math.round(v * 100) / 100;
  return (Object.is(r, -0) ? 0 : r).toString().replace("-", "−");
}
