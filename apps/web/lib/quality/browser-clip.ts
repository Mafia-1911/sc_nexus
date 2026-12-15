/**
 * The in-browser zero-shot engine (A-161): a CLIP vision model from the Hugging Face Hub run by
 * transformers.js on the visitor's machine. Used when the WinCLIP engine is not installed on the
 * API host (the hosted 512 MB API never has it). The image never leaves the browser.
 *
 * Text embeddings, thresholds and the evaluation come from `scripts/c5-clip.mjs`
 * (`public/c5/clip/<model>.json`), so only the vision model is downloaded (~90 MB, once; the
 * browser caches it).
 */
import type { PreTrainedModel, Processor, RawImage as RawImageT } from "@huggingface/transformers";

import { anomalyProb, combine, heatmap, windows } from "./winclip-lite";

export const BROWSER_MODELS = [
  { key: "clip-vit-base-patch32", id: "Xenova/clip-vit-base-patch32", label: "CLIP ViT-B/32", sizeMb: 89 },
  { key: "clip-vit-base-patch16", id: "Xenova/clip-vit-base-patch16", label: "CLIP ViT-B/16", sizeMb: 88 },
] as const;
export type BrowserModelKey = (typeof BROWSER_MODELS)[number]["key"];

export type CategoryEval = {
  images: number;
  defective: number;
  auroc_image: number;
  auroc_windows: number;
  auroc_combined: number;
  auroc_few_shot_bank: number;
  threshold: number;
  balanced_accuracy: number;
};

export type ClipMeta = {
  model: string;
  method: string;
  created: string;
  evaluation: Record<string, CategoryEval>;
  thresholds: Record<string, number>;
  note: string;
  classes: Record<string, { normal: number[]; anomalous: number[] }>;
};

export type BrowserResult = {
  score: number;
  threshold: number;
  windows: number[];
  /** 8 × 8 heatmap, row-major, 0–1. */
  heat: Float32Array;
  /** The image with the heatmap drawn over it (PNG data URL). */
  overlay: string;
  latencyMs: number;
};

type Engine = {
  meta: ClipMeta;
  processor: Processor;
  vision: PreTrainedModel;
  RawImage: typeof RawImageT;
};

const engines = new Map<BrowserModelKey, Promise<Engine>>();

/** Load (once per page) the model and its precomputed class embeddings. `onProgress` gets 0–100
 *  while the model files download. */
export function loadModel(key: BrowserModelKey, onProgress?: (pct: number) => void): Promise<Engine> {
  const cached = engines.get(key);
  if (cached) return cached;
  const spec = BROWSER_MODELS.find((m) => m.key === key)!;
  const loading = (async () => {
    const tf = await import("@huggingface/transformers");
    tf.env.allowLocalModels = false;
    const files = new Map<string, { loaded: number; total: number }>();
    const progress_callback = (p: { status: string; file?: string; loaded?: number; total?: number }) => {
      if (p.status !== "progress" || !p.file || !p.total) return;
      files.set(p.file, { loaded: p.loaded ?? 0, total: p.total });
      let loaded = 0;
      let total = 0;
      for (const f of files.values()) {
        loaded += f.loaded;
        total += f.total;
      }
      onProgress?.(Math.min(100, Math.round((100 * loaded) / total)));
    };
    const [meta, processor, vision] = await Promise.all([
      fetch(`/c5/clip/${key}.json`).then((r) => {
        if (!r.ok) throw new Error(`model settings ${r.status}`);
        return r.json() as Promise<ClipMeta>;
      }),
      tf.AutoProcessor.from_pretrained(spec.id, { progress_callback }),
      tf.CLIPVisionModelWithProjection.from_pretrained(spec.id, { dtype: "q8", device: "wasm", progress_callback }),
    ]);
    return { meta, processor, vision, RawImage: tf.RawImage };
  })();
  loading.catch(() => engines.delete(key));
  engines.set(key, loading);
  return loading;
}

/** Thresholds for categories without gallery images (zipper): the mean of the evaluated ones. */
export function thresholdFor(meta: ClipMeta, category: string): number {
  const known = meta.thresholds[category];
  if (known !== undefined) return known;
  const all = Object.values(meta.thresholds);
  return all.length ? all.reduce((a, b) => a + b, 0) / all.length : 0.5;
}

function ramp(t: number): [number, number, number] {
  // teal → amber → red: low to high relative anomaly
  const stops: [number, number, number][] = [
    [11, 122, 128],
    [230, 170, 40],
    [205, 45, 45],
  ];
  const x = Math.min(1, Math.max(0, t)) * (stops.length - 1);
  const i = Math.min(stops.length - 2, Math.floor(x));
  const f = x - i;
  return [0, 1, 2].map((c) => Math.round(stops[i][c] + f * (stops[i + 1][c] - stops[i][c]))) as [number, number, number];
}

async function drawOverlay(src: string, heat: Float32Array, grid: number): Promise<string> {
  const img = new Image();
  img.src = src;
  await img.decode();
  const scale = Math.min(1, 512 / Math.max(img.naturalWidth, img.naturalHeight));
  const w = Math.round(img.naturalWidth * scale);
  const h = Math.round(img.naturalHeight * scale);
  const canvas = document.createElement("canvas");
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext("2d")!;
  ctx.drawImage(img, 0, 0, w, h);
  const lo = Math.min(...heat);
  const hi = Math.max(...heat);
  const cells = document.createElement("canvas");
  cells.width = grid;
  cells.height = grid;
  const cctx = cells.getContext("2d")!;
  const data = cctx.createImageData(grid, grid);
  heat.forEach((v, i) => {
    const t = hi - lo > 1e-6 ? (v - lo) / (hi - lo) : 0;
    const [r, g, b] = ramp(t);
    data.data.set([r, g, b, Math.round(60 + 140 * t)], i * 4);
  });
  cctx.putImageData(data, 0, 0);
  ctx.imageSmoothingEnabled = true;
  ctx.globalAlpha = 0.6;
  ctx.drawImage(cells, 0, 0, w, h);
  return canvas.toDataURL("image/png");
}

/** Score one image (a same-origin URL or an object URL) for `category`. */
export async function inspectInBrowser(
  key: BrowserModelKey,
  src: string,
  category: string,
  onProgress?: (pct: number) => void,
): Promise<BrowserResult> {
  const engine = await loadModel(key, onProgress);
  const classes = engine.meta.classes[category];
  if (!classes) throw new Error(`no prompts for ${category}`);
  const started = performance.now();
  const image = await engine.RawImage.fromURL(src);
  const embed = async (img: RawImageT) => {
    const out = (await engine.vision(await engine.processor(img))) as { image_embeds: { data: Float32Array } };
    return out.image_embeds.data;
  };
  const whole = anomalyProb(await embed(image), classes.normal, classes.anomalous);
  const wins = windows();
  const probs: number[] = [];
  for (const w of wins) {
    const box = [w.x * image.width, w.y * image.height, (w.x + w.w) * image.width - 1, (w.y + w.h) * image.height - 1].map(
      Math.round,
    ) as [number, number, number, number];
    probs.push(anomalyProb(await embed(await image.crop(box)), classes.normal, classes.anomalous));
  }
  const grid = 8;
  const heat = heatmap(wins, probs, grid);
  const latencyMs = performance.now() - started;
  return {
    score: combine(whole, probs),
    threshold: thresholdFor(engine.meta, category),
    windows: probs,
    heat,
    overlay: await drawOverlay(src, heat, grid),
    latencyMs,
  };
}
