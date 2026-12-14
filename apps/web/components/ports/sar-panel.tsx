import { Satellite } from "lucide-react";

import { Provenance } from "@/components/data-badge";
import { ErrorNote } from "@/components/kpi-strip";
import { Badge } from "@/components/ui/badge";
import { Card, CardFooter, CardHeader } from "@/components/ui/card";
import { api } from "@/lib/api/server";
import type { components } from "@/lib/api/types";
import { fmt } from "@/lib/utils";

type Pass = components["schemas"]["SarPassOut"];

const day = (d: string) => new Date(`${d}T00:00:00Z`).toLocaleDateString("en-GB", { day: "numeric", month: "short", timeZone: "UTC" });

/** One bar per Sentinel-1 pass: ships matched to an AIS broadcast below, ships with no match on top. */
function Passes({ passes, split }: { passes: Pass[]; split: boolean }) {
  const w = 640;
  const h = 170;
  const pad = { l: 34, r: 8, t: 10, b: 24 };
  const hi = Math.max(...passes.map((p) => p.total), 1);
  const step = (w - pad.l - pad.r) / passes.length;
  const bw = Math.max(step - 3, 2);
  const y = (v: number) => h - pad.b - (v / hi) * (h - pad.t - pad.b);
  const ticks = [...new Set([0, Math.floor(passes.length / 2), passes.length - 1])];
  return (
    <figure>
      <svg viewBox={`0 0 ${w} ${h}`} className="w-full rounded-[var(--radius-control)] bg-[var(--chart-surface)]" role="img" aria-label={split ? "Ships seen by radar on each satellite pass, split into matched to AIS and no AIS match" : "Ships seen by radar on each satellite pass"}>
        {[0, hi / 2, hi].map((v) => (
          <g key={v}>
            <line x1={pad.l} x2={w - pad.r} y1={y(v)} y2={y(v)} stroke="var(--border)" strokeDasharray="2 3" />
            <text x={pad.l - 4} y={y(v) + 3} textAnchor="end" className="fill-[var(--text-muted)] text-[9px]">{fmt(v, 0)}</text>
          </g>
        ))}
        {passes.map((p, i) => {
          const x = pad.l + i * step + 1.5;
          const matched = split ? (p.matched ?? 0) : p.total;
          return (
            <g key={p.date}>
              <title>{split ? `${day(p.date)}: ${p.total} ships, ${p.matched} matched to AIS, ${p.dark} with no AIS match` : `${day(p.date)}: ${p.total} ships`}</title>
              <rect x={x} y={y(matched)} width={bw} height={h - pad.b - y(matched)} fill="var(--series-1)" />
              {split && p.dark ? <rect x={x} y={y(p.total)} width={bw} height={y(matched) - y(p.total)} fill="var(--warn)" fillOpacity={0.85} /> : null}
            </g>
          );
        })}
        {ticks.map((i) => (
          <text key={i} x={pad.l + i * step + step / 2} y={h - 8} textAnchor="middle" className="fill-[var(--text-muted)] text-[9px]">
            {passes[i] ? day(passes[i].date) : ""}
          </text>
        ))}
      </svg>
      <figcaption className="mt-1 flex flex-wrap gap-3 text-[11px] text-muted">
        <span className="flex items-center gap-1"><span className="h-2 w-3 bg-[var(--series-1)]" />{split ? "matched to an AIS broadcast" : "ships detected"}</span>
        {split ? <span className="flex items-center gap-1"><span className="h-2 w-3 bg-[var(--warn)]" />no AIS match (&ldquo;dark&rdquo;)</span> : null}
      </figcaption>
    </figure>
  );
}

/** F-2: Sentinel-1 radar detections over Chattogram's outer anchorage (GFW), beside AIS. */
export async function SarPanel() {
  const { data, error } = await (await api()).GET("/api/v1/ports/{locode}/sar", { params: { path: { locode: "BDCGP" } } });
  if (error || !data) return <ErrorNote what="satellite detections" />;
  const s = data.data;
  if (!s.passes.length) return null;
  const last = s.latest;
  return (
    <Card data-testid="sar-panel">
      <CardHeader
        title="Seen from space"
        subtitle="Ships Sentinel-1 radar detected over the outer anchorage on each pass, through cloud and at night, against the AIS signals they broadcast"
        aside={
          <Badge tone="warn" title={s.licence}>
            non-commercial
          </Badge>
        }
      />
      <div className="grid gap-4 lg:grid-cols-[2fr_1fr]">
        <Passes passes={s.passes} split={s.has_matching} />
        <dl className="grid content-start gap-2 text-sm">
          {last ? (
            <div className="rounded-[var(--radius-control)] border border-border p-2">
              <dt className="flex items-center gap-1.5 text-muted">
                <Satellite className="size-3.5" aria-hidden />
                Last pass, {day(last.date)}
              </dt>
              <dd className="tabular text-base font-semibold" data-testid="sar-latest">
                {fmt(last.total, 0)} ships
                {last.dark != null ? (
                  <span className="font-normal text-muted">
                    {" "}
                    · {fmt(last.matched ?? 0, 0)} on AIS · <span className="text-warn">{fmt(last.dark, 0)} with no AIS match</span>
                  </span>
                ) : null}
              </dd>
            </div>
          ) : null}
          {s.dark_share != null ? (
            <div className="rounded-[var(--radius-control)] border border-border p-2">
              <dt className="text-muted">No AIS match, all {s.passes.length} passes</dt>
              <dd className="tabular text-base font-semibold">{fmt(s.dark_share * 100, 0)} % of detections</dd>
            </div>
          ) : (
            <div className="rounded-[var(--radius-control)] border border-border p-2">
              <dt className="text-muted">AIS matching</dt>
              <dd className="text-xs text-muted">The scenario&apos;s simulated passes count ships but do not match them to AIS.</dd>
            </div>
          )}
          {last?.top_flags.length ? (
            <div className="rounded-[var(--radius-control)] border border-border p-2">
              <dt className="text-muted">Flags matched on the last pass</dt>
              <dd className="mt-1 flex flex-wrap gap-1">
                {last.top_flags.map((f) => (
                  <span key={f.flag} className="tabular rounded-full border border-border px-2 py-0.5 text-xs">
                    {f.flag} {f.detections}
                  </span>
                ))}
              </dd>
            </div>
          ) : null}
        </dl>
      </div>
      <ul className="mt-3 flex flex-col gap-0.5 text-xs text-muted">
        {s.notes.map((n) => (
          <li key={n}>{n}</li>
        ))}
        <li>{s.licence}.</li>
      </ul>
      <CardFooter>
        <Provenance meta={data.meta} />
      </CardFooter>
    </Card>
  );
}
