// Text embeddings and evaluation for the in-browser zero-shot inspector (A-161).
//
//   cd apps/web && node scripts/c5-clip.mjs <gallery-dir> [model ...]
//
// <gallery-dir> holds gallery-<category>.json files saved from GET /api/v1/quality/gallery
// (labelled MVTec AD test images; their 256 px thumbnails are in public/c5/gallery). For each
// model it writes public/c5/clip/<model>.json: the "normal" and "damaged" class embeddings per
// category (so the browser only downloads the vision model), a threshold per category and the
// AUROC of three scores on the gallery. Thresholds are tuned on the same images they are
// scored on, so the accuracy shown is optimistic; AUROC does not depend on the threshold.
// Model files are cached under data/cache/hf-js (not ~/.cache).
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

import {
  AutoProcessor,
  AutoTokenizer,
  CLIPTextModelWithProjection,
  CLIPVisionModelWithProjection,
  RawImage,
  env,
} from "@huggingface/transformers";

import {
  OBJECTS,
  STATES_ANOMALOUS,
  STATES_NORMAL,
  TEMPLATES,
  anomalyProb,
  auroc,
  classEmbedding,
  combine,
  prompts,
  windows,
} from "../lib/quality/winclip-lite.ts";

const here = dirname(fileURLToPath(import.meta.url));
const web = join(here, "..");
env.cacheDir = join(web, "../../data/cache/hf-js");

const [galleryDir, ...models] = process.argv.slice(2);
if (!galleryDir) throw new Error("usage: node scripts/c5-clip.mjs <gallery-dir> [model ...]");
const MODELS = models.length ? models : ["Xenova/clip-vit-base-patch32", "Xenova/clip-vit-base-patch16"];
const EVAL = ["capsule", "pill", "carpet", "leather"]; // stitch: 3 good images, too few to score
const round = (v) => Array.from(v, (x) => Math.round(x * 1e5) / 1e5);

async function textEmbeddings(id) {
  const tokenizer = await AutoTokenizer.from_pretrained(id);
  const text = await CLIPTextModelWithProjection.from_pretrained(id, { dtype: "q8" });
  const out = {};
  for (const [category, object] of Object.entries(OBJECTS)) {
    const p = prompts(object);
    const embed = async (list) => {
      const { text_embeds } = await text(tokenizer(list, { padding: true, truncation: true }));
      const [n, d] = text_embeds.dims;
      return Array.from({ length: n }, (_, i) => text_embeds.data.slice(i * d, (i + 1) * d));
    };
    out[category] = { normal: classEmbedding(await embed(p.normal)), anomalous: classEmbedding(await embed(p.anomalous)) };
  }
  return out;
}

/** Best threshold by balanced accuracy (Youden's J) and that accuracy. */
function threshold(scores, defect) {
  let best = { t: 0.5, bacc: 0 };
  for (const t of [...new Set(scores)].sort((a, b) => a - b)) {
    const tp = scores.filter((s, i) => defect[i] && s >= t).length;
    const tn = scores.filter((s, i) => !defect[i] && s < t).length;
    const pos = defect.filter(Boolean).length;
    const bacc = (tp / pos + tn / (defect.length - pos)) / 2;
    if (bacc > best.bacc) best = { t, bacc };
  }
  return { threshold: Math.round(best.t * 1e4) / 1e4, balanced_accuracy: Math.round(best.bacc * 1000) / 1000 };
}

for (const id of MODELS) {
  const started = Date.now();
  const classes = await textEmbeddings(id);
  const processor = await AutoProcessor.from_pretrained(id);
  const vision = await CLIPVisionModelWithProjection.from_pretrained(id, { dtype: "q8" });
  const embed = async (img) => (await vision(await processor(img))).image_embeds.data;
  const wins = windows();
  const evaluation = {};
  const thresholds = {};
  for (const category of EVAL) {
    const items = JSON.parse(readFileSync(join(galleryDir, `gallery-${category}.json`), "utf8")).data;
    const { normal, anomalous } = classes[category];
    const image = [];
    const windowMax = [];
    const combined = [];
    const ours = [];
    const defect = [];
    for (const item of items) {
      const file = join(web, "public/c5", item.image_url.replace(/\.(jpg|png)$/, ".webp"));
      const img = await RawImage.read(file);
      const whole = anomalyProb(await embed(img), normal, anomalous);
      const probs = [];
      for (const w of wins) {
        const box = [w.x * img.width, w.y * img.height, (w.x + w.w) * img.width - 1, (w.y + w.h) * img.height - 1].map(Math.round);
        probs.push(anomalyProb(await embed(await img.crop(box)), normal, anomalous));
      }
      image.push(whole);
      windowMax.push(Math.max(...probs));
      combined.push(combine(whole, probs));
      ours.push(item.score);
      defect.push(item.label !== "good");
    }
    const r = (x) => Math.round(x * 1000) / 1000;
    evaluation[category] = {
      images: items.length,
      defective: defect.filter(Boolean).length,
      auroc_image: r(auroc(image, defect)),
      auroc_windows: r(auroc(windowMax, defect)),
      auroc_combined: r(auroc(combined, defect)),
      auroc_few_shot_bank: r(auroc(ours, defect)),
      ...threshold(combined, defect),
    };
    thresholds[category] = evaluation[category].threshold;
    console.log(id, category, JSON.stringify(evaluation[category]));
  }
  const out = {
    model: id,
    dtype: "q8",
    method: "WinCLIP-lite: whole image + 9 half-size windows; score = mean(image, max(image, windows))",
    prompts: { states_normal: STATES_NORMAL.length, states_anomalous: STATES_ANOMALOUS.length, templates: TEMPLATES.length },
    created: new Date().toISOString().slice(0, 10),
    evaluation,
    thresholds,
    note: "Thresholds tuned on the scored gallery images (MVTec AD test split): accuracy is optimistic.",
    classes: Object.fromEntries(
      Object.entries(classes).map(([k, v]) => [k, { normal: round(v.normal), anomalous: round(v.anomalous) }]),
    ),
  };
  const dir = join(web, "public/c5/clip");
  mkdirSync(dir, { recursive: true });
  writeFileSync(join(dir, `${id.split("/")[1]}.json`), JSON.stringify(out));
  console.log(id, "done in", Math.round((Date.now() - started) / 1000), "s");
}
