/**
 * WinCLIP-lite (A-161): zero-shot defect scoring with a CLIP model from the Hugging Face Hub,
 * run in the browser with transformers.js. The idea of WinCLIP (Jeong et al., CVPR 2023) in a
 * small form: compare the whole image and overlapping windows with "normal" and "damaged"
 * prompt ensembles; a window's anomaly probability spreads over the cells it covers (harmonic
 * mean) to give a coarse heatmap.
 *
 * Pure functions, no imports: the browser engine (`browser-clip.ts`) and the offline
 * evaluation (`scripts/c5-clip.mjs`, run with Node's type stripping) share this file, so the
 * published numbers come from the same code the page runs.
 */

/** WinCLIP's compositional prompt ensemble (states × templates). */
export const STATES_NORMAL = [
  "{}",
  "flawless {}",
  "perfect {}",
  "unblemished {}",
  "{} without flaw",
  "{} without defect",
  "{} without damage",
];
export const STATES_ANOMALOUS = ["damaged {}", "broken {}", "{} with flaw", "{} with defect", "{} with damage"];
export const TEMPLATES = [
  "a cropped photo of the {}.",
  "a close-up photo of a {}.",
  "a close-up photo of the {}.",
  "a bright photo of a {}.",
  "a dark photo of the {}.",
  "a photo of the {}.",
  "a photo of a {}.",
  "a photo of the small {}.",
  "a photo of the large {}.",
  "a jpeg corrupted photo of a {}.",
  "a blurry photo of the {}.",
  "a photo of a {} for visual inspection.",
  "a photo of the {} for anomaly detection.",
];

/** What the prompts call each inspection category. */
export const OBJECTS: Record<string, string> = {
  zipper: "zipper",
  capsule: "capsule",
  pill: "pill",
  carpet: "carpet",
  leather: "leather",
  stitch: "stitched seam",
};

const fill = (pattern: string, value: string) => pattern.replace("{}", value);

export function prompts(object: string): { normal: string[]; anomalous: string[] } {
  const expand = (states: string[]) =>
    states.flatMap((state) => TEMPLATES.map((template) => fill(template, fill(state, object))));
  return { normal: expand(STATES_NORMAL), anomalous: expand(STATES_ANOMALOUS) };
}

export function normalize(v: ArrayLike<number>): Float32Array {
  let sum = 0;
  for (let i = 0; i < v.length; i++) sum += v[i] * v[i];
  const n = Math.sqrt(sum) || 1;
  const out = new Float32Array(v.length);
  for (let i = 0; i < v.length; i++) out[i] = v[i] / n;
  return out;
}

/** Mean of L2-normalised rows, normalised again: one class embedding per prompt set. */
export function classEmbedding(rows: ArrayLike<number>[]): Float32Array {
  const dim = rows[0].length;
  const acc = new Float32Array(dim);
  for (const row of rows) {
    const r = normalize(row);
    for (let i = 0; i < dim; i++) acc[i] += r[i];
  }
  return normalize(acc);
}

function dot(a: ArrayLike<number>, b: ArrayLike<number>): number {
  let s = 0;
  for (let i = 0; i < a.length; i++) s += a[i] * b[i];
  return s;
}

/** P(damaged) for one embedding: softmax over the two class similarities (CLIP scale 100). */
export function anomalyProb(embedding: ArrayLike<number>, normal: ArrayLike<number>, anomalous: ArrayLike<number>): number {
  const e = normalize(embedding);
  const a = 100 * dot(e, anomalous);
  const n = 100 * dot(e, normal);
  return 1 / (1 + Math.exp(n - a));
}

/** A crop in fractions of the image (0–1). */
export type Window = { x: number; y: number; w: number; h: number };

/** Half-size windows on a 3 × 3 grid (stride a quarter): every point is covered at least once. */
export function windows(): Window[] {
  const out: Window[] = [];
  for (const y of [0, 0.25, 0.5]) for (const x of [0, 0.25, 0.5]) out.push({ x, y, w: 0.5, h: 0.5 });
  return out;
}

/** Heatmap on a `grid` × `grid` raster: harmonic mean of the probabilities of the windows that
 *  cover each cell (WinCLIP's aggregation). Row-major, values 0–1. */
export function heatmap(wins: Window[], probs: number[], grid = 8): Float32Array {
  const out = new Float32Array(grid * grid);
  for (let gy = 0; gy < grid; gy++) {
    for (let gx = 0; gx < grid; gx++) {
      const cx = (gx + 0.5) / grid;
      const cy = (gy + 0.5) / grid;
      let inv = 0;
      let k = 0;
      wins.forEach((w, i) => {
        if (cx >= w.x && cx <= w.x + w.w && cy >= w.y && cy <= w.y + w.h) {
          inv += 1 / Math.max(probs[i], 1e-6);
          k += 1;
        }
      });
      out[gy * grid + gx] = k ? k / inv : 0;
    }
  }
  return out;
}

/** Image score: the mean of the whole-image probability and the most anomalous window (a
 *  small defect rarely moves the whole-image embedding much). */
export function combine(imageProb: number, windowProbs: number[]): number {
  return 0.5 * imageProb + 0.5 * Math.max(imageProb, ...windowProbs);
}

/** Area under the ROC curve (defect = positive); ties count half. */
export function auroc(scores: number[], defect: boolean[]): number {
  const pos = scores.filter((_, i) => defect[i]);
  const neg = scores.filter((_, i) => !defect[i]);
  if (!pos.length || !neg.length) return Number.NaN;
  let wins = 0;
  for (const p of pos) for (const n of neg) wins += p > n ? 1 : p === n ? 0.5 : 0;
  return wins / (pos.length * neg.length);
}
