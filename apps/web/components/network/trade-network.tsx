"use client";

import { ExternalLink } from "lucide-react";
import { useEffect, useState, useTransition } from "react";

import { runTradeWhatIf } from "@/app/(app)/network/actions";
import { DataBadge, Provenance } from "@/components/data-badge";
import { TradeSankey } from "@/components/network/trade-sankey";
import { Badge } from "@/components/ui/badge";
import { Card, CardFooter, CardHeader } from "@/components/ui/card";
import { usd, type Meta, type TradeNetwork, type TradeWhatIf } from "@/lib/c1";
import { dhakaTime } from "@/lib/utils";

const pct = (v: number | null | undefined) =>
  v === null || v === undefined ? "—" : `${Math.round(v * 100)} %`;
// DOJ/FTC 2023 merger guidelines: HHI above 1,800 is highly concentrated, 1,000-1,800 moderately.
const HHI_HIGH = 1800;
const DAYS = [7, 14, 30, 60, 90];

function Stat({
  label,
  value,
  hint,
}: {
  label: string;
  value: string;
  hint: string;
}) {
  return (
    <Card className="p-3">
      <p className="text-xs text-muted">{label}</p>
      <p className="tabular mt-1 text-xl font-semibold tracking-tight">
        {value}
      </p>
      <p className="mt-0.5 text-[11px] text-muted">{hint}</p>
    </Card>
  );
}

function ShareBar({ share }: { share: number }) {
  return (
    <span className="inline-flex items-center gap-1.5 whitespace-nowrap">
      <span
        className="h-1.5 w-16 overflow-hidden rounded-full bg-surface-2"
        aria-hidden
      >
        <span
          className="block h-full rounded-full bg-primary"
          style={{ width: `${Math.round(share * 100)}%` }}
        />
      </span>
      <span className="tabular">{pct(share)}</span>
    </span>
  );
}

function WhatIfPanel({
  net,
  country,
  setCountry,
}: {
  net: TradeNetwork;
  country: string;
  setCountry: (c: string) => void;
}) {
  const [share, setShare] = useState(50);
  const [days, setDays] = useState(30);
  const [result, setResult] = useState<TradeWhatIf | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [pending, start] = useTransition();
  const run = (c = country, p = share, d = days) =>
    start(async () => {
      const r = await runTradeWhatIf({ country: c, pct: p, days: d });
      setResult(r.data ?? null);
      setError(r.error ?? null);
    });
  // Run once for the default (the largest supplier) and whenever a supplier is picked in the diagram.
  useEffect(() => {
    run(country);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [country]);
  return (
    <Card data-testid="trade-whatif">
      <CardHeader
        title="What if a supplier country stops shipping?"
        subtitle="Real annual flows, pro-rata for the window. Pick a country here or click one in the diagram."
      />
      <form
        className="grid grid-cols-1 gap-3 text-xs sm:grid-cols-3"
        onSubmit={(e) => {
          e.preventDefault();
          run();
        }}
      >
        <label className="flex flex-col gap-1">
          <span className="text-muted">Supplier country</span>
          <select
            value={country}
            onChange={(e) => setCountry(e.target.value)}
            className="rounded-[var(--radius-control)] border border-border bg-surface px-2 py-1.5"
            data-testid="trade-whatif-country"
          >
            {net.suppliers.slice(0, 20).map((s) => (
              <option key={s.iso3} value={s.iso3}>
                {s.name} ({pct(s.share_of_inputs)} of inputs)
              </option>
            ))}
          </select>
        </label>
        <label className="flex flex-col gap-1">
          <span className="text-muted">
            Supply lost:{" "}
            <strong className="tabular text-text">{share} %</strong>
          </span>
          <input
            type="range"
            min={10}
            max={100}
            step={10}
            value={share}
            onChange={(e) => setShare(Number(e.target.value))}
          />
        </label>
        <label className="flex flex-col gap-1">
          <span className="text-muted">For</span>
          <select
            value={days}
            onChange={(e) => setDays(Number(e.target.value))}
            className="rounded-[var(--radius-control)] border border-border bg-surface px-2 py-1.5"
          >
            {DAYS.map((d) => (
              <option key={d} value={d}>
                {d} days
              </option>
            ))}
          </select>
        </label>
        <button
          type="submit"
          disabled={pending}
          className="rounded-[var(--radius-control)] bg-primary px-3 py-2 font-semibold text-on-primary disabled:opacity-60 sm:col-span-3"
          data-testid="trade-whatif-run"
        >
          {pending ? "Running…" : "Run the what-if"}
        </button>
      </form>
      {error ? <p className="mt-3 text-xs text-danger">{error}</p> : null}
      {result ? (
        <div
          className="mt-4 space-y-3"
          aria-live="polite"
          data-testid="trade-whatif-result"
        >
          <p className="text-sm">
            <span className="tabular text-lg font-semibold">
              {usd(result.lost_usd)}
            </span>{" "}
            of inputs from {result.name} would not arrive in {result.days} days
            ({result.pct} % of its supply).
          </p>
          <table className="w-full text-xs">
            <thead className="text-left text-muted">
              <tr>
                <th className="py-1 font-medium">Input</th>
                <th className="py-1 font-medium">{result.name}&apos;s share</th>
                <th className="py-1 text-right font-medium">Lost</th>
                <th className="py-1 pl-3 font-medium">Who else supplies it</th>
              </tr>
            </thead>
            <tbody>
              {result.inputs.slice(0, 8).map((h) => (
                <tr key={h.hs} className="border-t border-border">
                  <td className="py-1.5">{h.label}</td>
                  <td className="py-1.5">
                    <ShareBar share={h.country_share} />
                  </td>
                  <td className="tabular py-1.5 text-right">
                    {usd(h.lost_usd)}
                  </td>
                  <td className="py-1.5 pl-3 text-muted">
                    {h.alternatives.length
                      ? h.alternatives
                          .map((a) => `${a.name} ${pct(a.share)}`)
                          .join(", ")
                      : "nobody else reported"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {result.sectors.length ? (
            <p className="text-xs text-muted">
              Exports exposed in the same window:{" "}
              {result.sectors
                .map((s) => `${s.label} ${usd(s.exports_in_window_usd)}`)
                .join(" · ")}
              .
            </p>
          ) : null}
          <ul className="list-disc space-y-0.5 pl-4 text-[11px] text-muted">
            {result.notes.map((n) => (
              <li key={n}>{n}</li>
            ))}
          </ul>
        </div>
      ) : null}
    </Card>
  );
}

export function TradeNetworkView({
  net,
  meta,
}: {
  net: TradeNetwork;
  meta: Meta;
}) {
  const [country, setCountry] = useState(net.suppliers[0]?.iso3 ?? "CHN");
  if (!net.available) {
    return (
      <Card>
        <p className="text-sm">No real trade rows are loaded yet.</p>
        <CardFooter>
          <Provenance meta={meta} />
        </CardFooter>
      </Card>
    );
  }
  const single = net.concentration.filter((c) => c.single_country);
  const years = Object.entries(net.coverage.years)
    .map(([y, n]) => `${y}: ${n}`)
    .join(", ");
  return (
    <div className="space-y-4" data-testid="trade-network">
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Stat
          label="Garment and pharma inputs bought"
          value={`${usd(net.totals.inputs_usd)}/yr`}
          hint={`from ${net.coverage.supplier_reporters} reporting countries`}
        />
        <Stat
          label="Garments and medicines sold abroad"
          value={`${usd(net.totals.exports_usd)}/yr`}
          hint={`to ${net.coverage.market_reporters} reporting countries`}
        />
        <Stat
          label="Inputs mostly from one country"
          value={`${single.length} of ${net.concentration.length}`}
          hint={
            single.length
              ? `e.g. ${single[0].label}: ${single[0].top[0]?.name} ${pct(single[0].top1_share)}`
              : "none above 50 %"
          }
        />
        <Stat
          label="Largest supplier"
          value={net.suppliers[0]?.name ?? "—"}
          hint={`${pct(net.suppliers[0]?.share_of_inputs)} of tracked inputs`}
        />
      </div>

      <Card>
        <CardHeader
          title="Who Bangladesh depends on, and who depends on Bangladesh"
          subtitle="Ribbons are real annual US$ (left and right halves on their own scales); dashed lines show which sectors use an input. Hover to trace, click a supplier for the what-if."
          aside={
            <DataBadge
              mode={meta.mode}
              sources={meta.sources}
              asOf={meta.as_of}
              modes={meta.modes}
            />
          }
        />
        <TradeSankey
          nodes={net.nodes}
          links={net.links}
          picked={country}
          onPick={setCountry}
        />
        <ul
          className="mt-2 flex flex-wrap gap-3 text-xs text-muted"
          aria-label="Legend"
        >
          {[
            ["Garment inputs", "--primary"],
            ["Pharma inputs", "--ok"],
            ["Knitwear", "--primary"],
            ["Woven garments", "--info"],
            ["Home textiles", "--accent-sand"],
            ["Medicines", "--ok"],
          ].map(([label, v]) => (
            <li key={label} className="flex items-center gap-1.5">
              <span
                className="size-2.5 rounded-sm"
                style={{ background: `var(${v})` }}
                aria-hidden
              />
              {label}
            </li>
          ))}
          <li className="flex items-center gap-1.5">
            <span
              className="w-4 border-t border-dashed border-border-strong"
              aria-hidden
            />
            Used by (mapping, no value)
          </li>
        </ul>
      </Card>

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-[1.2fr_1fr]">
        <WhatIfPanel net={net} country={country} setCountry={setCountry} />
        <Card data-testid="trade-concentration">
          <CardHeader
            title="How concentrated is each input?"
            subtitle="Herfindahl-Hirschman index of the supplier shares (above 1,800 is highly concentrated)."
          />
          <table className="w-full text-xs">
            <thead className="text-left text-muted">
              <tr>
                <th className="py-1 font-medium">Input</th>
                <th className="py-1 text-right font-medium">US$/yr</th>
                <th className="py-1 pl-3 font-medium">Top supplier</th>
                <th className="py-1 text-right font-medium">HHI</th>
              </tr>
            </thead>
            <tbody>
              {net.concentration.map((c) => (
                <tr key={c.hs} className="border-t border-border align-top">
                  <td className="py-1.5">
                    {c.label}
                    <span className="block text-[11px] text-muted">
                      HS {c.hs} · {c.suppliers} suppliers
                      {c.sectors.length ? ` · for ${c.sectors.join(", ")}` : ""}
                    </span>
                  </td>
                  <td className="tabular py-1.5 text-right">
                    {usd(c.total_usd)}
                  </td>
                  <td className="py-1.5 pl-3">
                    <span className="block">{c.top[0]?.name ?? "—"}</span>
                    <ShareBar share={c.top1_share} />
                  </td>
                  <td className="py-1.5 text-right">
                    <span className="tabular block">
                      {c.hhi.toLocaleString("en-US", {
                        maximumFractionDigits: 0,
                      })}
                    </span>
                    {c.single_country ? (
                      <Badge tone="danger">One country</Badge>
                    ) : c.hhi > HHI_HIGH ? (
                      <Badge tone="warn">Concentrated</Badge>
                    ) : (
                      <Badge>Spread</Badge>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <Card>
          <CardHeader
            title="Suppliers"
            subtitle="Tracked inputs shipped to Bangladesh, with the World Bank logistics score (LPI, 1-5)."
          />
          <table className="w-full text-xs">
            <thead className="text-left text-muted">
              <tr>
                <th className="py-1 font-medium">Country</th>
                <th className="py-1 text-right font-medium">US$/yr</th>
                <th className="py-1 text-right font-medium">Share</th>
                <th className="py-1 text-right font-medium">LPI</th>
              </tr>
            </thead>
            <tbody>
              {net.suppliers.slice(0, 10).map((s) => (
                <tr key={s.iso3} className="border-t border-border">
                  <td className="py-1.5">
                    <button
                      type="button"
                      className="text-left underline-offset-2 hover:underline"
                      onClick={() => setCountry(s.iso3)}
                    >
                      {s.name}
                    </button>
                  </td>
                  <td className="tabular py-1.5 text-right">
                    {usd(s.value_usd)}
                  </td>
                  <td className="tabular py-1.5 text-right">
                    {pct(s.share_of_inputs)}
                  </td>
                  <td
                    className="tabular py-1.5 text-right"
                    title={s.lpi_year ? `LPI ${s.lpi_year}` : undefined}
                  >
                    {s.lpi?.toFixed(1) ?? "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
        <Card>
          <CardHeader
            title="Buyers"
            subtitle="Garments and medicines they report buying from Bangladesh."
          />
          <table className="w-full text-xs">
            <thead className="text-left text-muted">
              <tr>
                <th className="py-1 font-medium">Country</th>
                <th className="py-1 text-right font-medium">US$/yr</th>
                <th className="py-1 text-right font-medium">Share</th>
              </tr>
            </thead>
            <tbody>
              {net.markets.slice(0, 10).map((m) => (
                <tr key={m.iso3} className="border-t border-border">
                  <td className="py-1.5">{m.name}</td>
                  <td className="tabular py-1.5 text-right">
                    {usd(m.value_usd)}
                  </td>
                  <td className="tabular py-1.5 text-right">{pct(m.share)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
        <Card data-testid="trade-events">
          <CardHeader
            title="Recent disruptions"
            subtitle="Real events (trade-news radar, last 30 days) in the main supplier countries or at Chattogram."
          />
          {net.events.length ? (
            <ul className="space-y-2 text-xs">
              {net.events.map((e) => (
                <li
                  key={e.id}
                  className="border-t border-border pt-2 first:border-t-0 first:pt-0"
                >
                  <div className="flex items-start justify-between gap-2">
                    {e.url ? (
                      <a
                        href={e.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="hover:underline"
                      >
                        {e.title}
                        <ExternalLink
                          aria-hidden
                          className="ml-1 inline size-3"
                        />
                      </a>
                    ) : (
                      <span>{e.title}</span>
                    )}
                    <Badge>{e.type.replaceAll("_", " ")}</Badge>
                  </div>
                  <p className="mt-0.5 text-[11px] text-muted">
                    {e.when ? dhakaTime(e.when) : "date unknown"}
                    {e.countries.length ? ` · ${e.countries.join(", ")}` : ""}
                  </p>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-xs text-muted">
              No recent events in these countries.
            </p>
          )}
        </Card>
      </div>

      <Card>
        <CardHeader title="How to read this" />
        <ul className="list-disc space-y-1 pl-4 text-xs text-muted">
          {net.caveats.map((c) => (
            <li key={c}>{c}</li>
          ))}
          <li>
            Partners per latest year used: {years}. Countries and products only:
            no company is named or scored here. Pick a scenario in the top bar
            for the firm-level network (fictional firms).
          </li>
        </ul>
        <CardFooter>
          <Provenance meta={meta} />
        </CardFooter>
      </Card>
    </div>
  );
}
