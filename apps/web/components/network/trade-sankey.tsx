"use client";

import { useMemo, useState } from "react";

import { usd, type TradeLink, type TradeNode } from "@/lib/c1";

/**
 * Suppliers → inputs ⇢ export sectors → markets, as a hand-rolled SVG Sankey (no new dependency).
 * The left half (supplier → input) and the right half (sector → market) carry real annual USD,
 * each on its own scale; the dashed input ⇢ sector links are our mapping and carry no value.
 */

const W = 1100;
const H = 520;
const PAD = 14;
const NODE_W = 10;
const GAP = 6;
const COLS: Record<TradeNode["kind"], number> = {
  supplier: 170,
  input: 470,
  sector: 740,
  market: 920,
};
const KIND_ORDER: TradeNode["kind"][] = [
  "supplier",
  "input",
  "sector",
  "market",
];
// Ribbon colours by input industry (left) and by sector (right); labels and tables carry the same facts.
const SECTOR_VAR: Record<string, string> = {
  "61": "--primary",
  "62": "--info",
  "63": "--accent-sand",
  "3004": "--ok",
};
const PHARMA_INPUTS = new Set(["2941", "2933", "2936", "2937", "3002", "3004"]);

type Box = { node: TradeNode; x: number; y: number; h: number };
type Ribbon = {
  link: TradeLink;
  path: string;
  width: number;
  color: string;
  sy: number;
};

function layout(nodes: TradeNode[], links: TradeLink[]) {
  const boxes = new Map<string, Box>();
  const byKind = (k: TradeNode["kind"]) => nodes.filter((n) => n.kind === k);
  const sum = (k: TradeNode["kind"]) =>
    byKind(k).reduce((a, n) => a + n.value_usd, 0);
  const avail = (k: TradeNode["kind"]) =>
    H - 2 * PAD - Math.max(0, byKind(k).length - 1) * GAP;
  // One scale per half, so ribbon ends match their nodes on both sides.
  const left = Math.min(
    avail("supplier") / (sum("supplier") || 1),
    avail("input") / (sum("input") || 1),
  );
  const right = Math.min(
    avail("sector") / (sum("sector") || 1),
    avail("market") / (sum("market") || 1),
  );
  for (const kind of KIND_ORDER) {
    const scale = kind === "supplier" || kind === "input" ? left : right;
    const col = byKind(kind);
    const total =
      col.reduce((a, n) => a + Math.max(2, n.value_usd * scale), 0) +
      Math.max(0, col.length - 1) * GAP;
    let y = (H - total) / 2;
    for (const node of col) {
      const h = Math.max(2, node.value_usd * scale);
      boxes.set(node.id, { node, x: COLS[kind], y, h });
      y += h + GAP;
    }
  }
  const out = new Map<string, number>();
  const into = new Map<string, number>();
  const ribbons: Ribbon[] = [];
  const dashed: { link: TradeLink; path: string }[] = [];
  const flows = links
    .filter(
      (l) => l.kind === "flow" && boxes.has(l.source) && boxes.has(l.target),
    )
    .sort(
      (a, b) =>
        boxes.get(a.target)!.y - boxes.get(b.target)!.y ||
        boxes.get(a.source)!.y - boxes.get(b.source)!.y,
    );
  for (const link of flows) {
    const s = boxes.get(link.source)!;
    const scale = s.node.kind === "supplier" ? left : right;
    const w = Math.max(0.5, (link.value_usd ?? 0) * scale);
    const sy = s.y + (out.get(s.node.id) ?? 0);
    out.set(s.node.id, (out.get(s.node.id) ?? 0) + w);
    ribbons.push({ link, path: "", width: w, color: "", sy });
  }
  // Target offsets in source order, so ribbons do not cross inside a node.
  const order = [...ribbons].sort(
    (a, b) => boxes.get(a.link.source)!.y - boxes.get(b.link.source)!.y,
  );
  for (const r of order) {
    const s = boxes.get(r.link.source)!;
    const t = boxes.get(r.link.target)!;
    const ty = t.y + (into.get(t.node.id) ?? 0);
    into.set(t.node.id, (into.get(t.node.id) ?? 0) + r.width);
    const sy = r.sy;
    const x0 = s.x + NODE_W;
    const x1 = t.x;
    const xm = (x0 + x1) / 2;
    r.path =
      `M${x0},${sy}C${xm},${sy} ${xm},${ty} ${x1},${ty}` +
      `L${x1},${ty + r.width}C${xm},${ty + r.width} ${xm},${sy + r.width} ${x0},${sy + r.width}Z`;
    const hs = s.node.kind === "supplier" ? t.node.hs : s.node.hs;
    r.color =
      s.node.kind === "supplier"
        ? `var(${PHARMA_INPUTS.has(hs ?? "") ? "--ok" : "--primary"})`
        : `var(${SECTOR_VAR[hs ?? ""] ?? "--border-strong"})`;
  }
  for (const link of links.filter(
    (l) => l.kind === "uses" && boxes.has(l.source) && boxes.has(l.target),
  )) {
    const s = boxes.get(link.source)!;
    const t = boxes.get(link.target)!;
    const y0 = s.y + s.h / 2;
    const y1 = t.y + t.h / 2;
    const x0 = s.x + NODE_W;
    const xm = (x0 + t.x) / 2;
    dashed.push({
      link,
      path: `M${x0},${y0}C${xm},${y0} ${xm},${y1} ${t.x},${y1}`,
    });
  }
  return { boxes: [...boxes.values()], ribbons, dashed };
}

export function TradeSankey({
  nodes,
  links,
  onPick,
  picked,
}: {
  nodes: TradeNode[];
  links: TradeLink[];
  onPick?: (iso3: string) => void;
  picked?: string | null;
}) {
  const { boxes, ribbons, dashed } = useMemo(
    () => layout(nodes, links),
    [nodes, links],
  );
  const [hover, setHover] = useState<string | null>(null);
  const focus = hover ?? (picked ? `s:${picked}` : null);
  const lit = (l: TradeLink) =>
    !focus || l.source === focus || l.target === focus;
  const suppliers = nodes.filter((n) => n.kind === "supplier").length;
  const markets = nodes.filter((n) => n.kind === "market").length;
  return (
    <svg
      viewBox={`0 0 ${W} ${H}`}
      className="h-auto w-full"
      role="img"
      aria-label={`Trade network: ${suppliers} supplier groups, ${nodes.filter((n) => n.kind === "input").length} inputs, ${nodes.filter((n) => n.kind === "sector").length} export sectors and ${markets} market groups. The tables below list the same figures.`}
      data-testid="trade-sankey"
    >
      {[
        "Suppliers to Bangladesh",
        "Inputs (US$/yr)",
        "Export sectors",
        "Buyers (US$/yr)",
      ].map((t, i) => (
        <text
          key={t}
          x={[COLS.supplier + NODE_W, COLS.input, COLS.sector, COLS.market][i]}
          y={9}
          textAnchor={i === 0 ? "end" : "start"}
          className="fill-[var(--text-muted)] text-[11px] font-semibold uppercase"
        >
          {t}
        </text>
      ))}
      <g>
        {dashed.map((d) => (
          <path
            key={`${d.link.source}-${d.link.target}`}
            d={d.path}
            fill="none"
            stroke="var(--border-strong)"
            strokeDasharray="3 3"
            strokeWidth={1}
            opacity={lit(d.link) ? 0.7 : 0.12}
          />
        ))}
        {ribbons.map((r) => (
          <path
            key={`${r.link.source}-${r.link.target}`}
            d={r.path}
            fill={r.color}
            opacity={focus ? (lit(r.link) ? 0.62 : 0.06) : 0.3}
          >
            <title>
              {`${nodes.find((n) => n.id === r.link.source)?.label} → ${nodes.find((n) => n.id === r.link.target)?.label}: ${usd(r.link.value_usd)} a year`}
            </title>
          </path>
        ))}
      </g>
      <g>
        {boxes.map((b) => {
          const clickable = b.node.kind === "supplier" && b.node.iso3 && onPick;
          const labelLeft = b.node.kind === "supplier";
          return (
            <g
              key={b.node.id}
              onMouseEnter={() => setHover(b.node.id)}
              onMouseLeave={() => setHover(null)}
              onClick={clickable ? () => onPick!(b.node.iso3!) : undefined}
              className={clickable ? "cursor-pointer" : undefined}
            >
              <rect
                x={b.x}
                y={b.y}
                width={NODE_W}
                height={b.h}
                rx={2}
                fill={
                  b.node.kind === "sector"
                    ? `var(${SECTOR_VAR[b.node.hs ?? ""] ?? "--primary"})`
                    : "var(--text-muted)"
                }
                stroke={
                  picked && b.node.id === `s:${picked}` ? "var(--text)" : "none"
                }
                strokeWidth={2}
              />
              {b.h >= 9 || b.node.kind !== "input" ? (
                <text
                  x={labelLeft ? b.x - 6 : b.x + NODE_W + 6}
                  y={b.y + b.h / 2}
                  dy="0.35em"
                  textAnchor={labelLeft ? "end" : "start"}
                  className="fill-[var(--text)] text-[11px]"
                  style={{
                    paintOrder: "stroke",
                    stroke: "var(--surface)",
                    strokeWidth: 3,
                    strokeLinejoin: "round",
                  }}
                >
                  {b.node.label}
                  <tspan className="fill-[var(--text-muted)]">
                    {" "}
                    {usd(b.node.value_usd)}
                  </tspan>
                </text>
              ) : null}
              <title>{`${b.node.label}: ${usd(b.node.value_usd)} a year${clickable ? " (click for the what-if)" : ""}`}</title>
            </g>
          );
        })}
      </g>
    </svg>
  );
}
