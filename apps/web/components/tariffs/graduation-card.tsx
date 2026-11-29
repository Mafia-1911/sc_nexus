import { GraduationCap } from "lucide-react";

import { DataBadge, type Mode } from "@/components/data-badge";
import { Badge } from "@/components/ui/badge";
import { Card, CardHeader } from "@/components/ui/card";
import type { components } from "@/lib/api/types";
import { MARKETS, pct } from "@/lib/c6";
import { cn, fmt } from "@/lib/utils";

type Graduation = components["schemas"]["GraduationOut"];
type Exposure = components["schemas"]["ExposureOut"];
type MetaLike = {
  mode: string;
  sources?: string[];
  as_of?: string | null;
  modes?: Record<string, number>;
};

/** "Free", "12%", "9.6–12%", "≤ 18%" or "unknown": a range, never a guessed single number. */
function span(lo: number | null | undefined, hi: number | null | undefined): string {
  const a = lo ?? null;
  const b = hi ?? null;
  if (a === null && b === null) return "unknown";
  if (a === null) return `≤ ${pct(b).replace("Free", "0%")}`;
  if (b === null || a === b) return pct(a);
  return `${a === 0 ? "0" : pct(a).replace("%", "")}–${pct(b)}`;
}

const day = (d: string | null | undefined) =>
  d
    ? new Date(`${d}T00:00:00Z`).toLocaleDateString("en-GB", {
        day: "numeric",
        month: "short",
        year: "numeric",
        timeZone: "UTC",
      })
    : null;

const usd = (v: number) =>
  Math.abs(v) >= 1e6 ? `$${fmt(v / 1e6, 1)} M` : `$${fmt(v / 1e3, 0)} k`;

/** LDC graduation cliff (A-150): today's duty for Bangladesh against the range after each
 *  market's preference transition; with a scenario, the duty at stake on its order book. */
export function GraduationCard({
  data,
  meta,
  industry,
  exposure,
  exposureMeta,
}: {
  data: Graduation;
  meta: MetaLike;
  industry: string;
  exposure?: Exposure | null;
  exposureMeta?: MetaLike | null;
}) {
  const rows = data.rows.filter((r) => r.industry === industry);
  const products = [...new Map(rows.map((r) => [r.hs6, r.name])).entries()];
  const markets = MARKETS.filter((m) =>
    data.markets.some((x) => x.code === m.code),
  );
  const info = Object.fromEntries(data.markets.map((m) => [m.code, m]));
  const cell = (hs6: string, market: string) =>
    rows.find((r) => r.hs6 === hs6 && r.market === market);
  const notes = data.markets.filter((m) => m.rules_of_origin);
  return (
    <Card data-testid="graduation">
      <CardHeader
        title={`After LDC graduation (${day(data.graduation)})`}
        subtitle={`Duty Bangladesh pays today → once each preference ends. ${data.graduation_basis}`}
        aside={
          <span className="flex items-center gap-2">
            {data.verify ? (
              <Badge tone="warn" className="whitespace-nowrap" title="Dates and rules are cited but not yet checked by a person">
                to verify
              </Badge>
            ) : null}
            <DataBadge
              mode={meta.mode as Mode}
              sources={meta.sources}
              asOf={meta.as_of}
              modes={meta.modes}
            />
          </span>
        }
      />
      <div className="overflow-x-auto">
        <table className="w-full min-w-[640px] text-sm">
          <thead>
            <tr className="text-left text-xs text-muted">
              <th className="py-1 pr-3 font-medium">Product</th>
              {markets.map((m) => (
                <th key={m.code} className="px-2 py-1 font-medium">
                  {m.short}
                  <span className="block font-normal">
                    {info[m.code]?.preference_until
                      ? `preference until ${day(info[m.code].preference_until)}`
                      : "no preference change"}
                  </span>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {products.map(([hs6, name]) => (
              <tr key={hs6} className="border-t border-border">
                <td className="py-1.5 pr-3">
                  {name}{" "}
                  <span className="tabular text-xs text-muted">{hs6}</span>
                </td>
                {markets.map((m) => {
                  const c = cell(hs6, m.code);
                  if (!c)
                    return (
                      <td key={m.code} className="px-2 text-muted">
                        —
                      </td>
                    );
                  const now = span(c.today_lo, c.today_hi);
                  const later = span(c.after_lo, c.after_hi);
                  const rises =
                    (c.after_hi ?? 0) > (c.today_hi ?? 0) &&
                    c.rule !== "no_data";
                  return (
                    <td
                      key={m.code}
                      className="tabular px-2 py-1.5"
                      title={info[m.code]?.after_label}
                    >
                      <span className="text-muted">
                        {c.today_is_ceiling && now !== "unknown"
                          ? `≤ ${now.replace("Free", "0%")}`
                          : now}
                      </span>
                      <span aria-hidden> → </span>
                      <span className="sr-only"> then </span>
                      <span
                        className={cn("font-semibold", rises && "text-warn")}
                      >
                        {later}
                      </span>
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <ul className="mt-3 flex flex-col gap-1 text-xs text-muted">
        {data.markets.map((m) => (
          <li key={m.code}>
            <span className="font-medium text-text">
              {MARKETS.find((x) => x.code === m.code)?.short ?? m.code}:
            </span>{" "}
            {m.after_label}
            {m.until_basis ? ` (${m.until_basis})` : ""}
          </li>
        ))}
        {notes.map((m) => (
          <li key={`roo-${m.code}`}>
            <span className="font-medium text-text">
              Rules of origin, {MARKETS.find((x) => x.code === m.code)?.short}:
            </span>{" "}
            {m.rules_of_origin}
          </li>
        ))}
      </ul>
      {exposure && exposure.markets.length ? (
        <div
          className="mt-3 border-t border-border pt-3"
          data-testid="graduation-exposure"
        >
          <div className="mb-2 flex items-center justify-between gap-2">
            <p className="flex items-center gap-2 text-sm font-medium">
              <GraduationCap className="size-4 text-primary" aria-hidden />
              Duty on this scenario&apos;s open orders, if they shipped after
              the cliff
            </p>
            {exposureMeta ? (
              <DataBadge
                mode={exposureMeta.mode as Mode}
                sources={exposureMeta.sources}
                modes={exposureMeta.modes}
              />
            ) : null}
          </div>
          <dl className="grid grid-cols-1 gap-2 sm:grid-cols-3">
            {exposure.markets.map((m) => {
              const extraLo = m.duty_after_lo_usd - m.duty_today_hi_usd;
              const extraHi = m.duty_after_hi_usd - m.duty_today_lo_usd;
              return (
                <div
                  key={m.market}
                  className="rounded-[var(--radius-control)] border border-border p-2"
                >
                  <dt className="text-xs text-muted">
                    {MARKETS.find((x) => x.code === m.market)?.name ?? m.market}{" "}
                    · {m.orders} orders, {usd(m.revenue_usd)}
                  </dt>
                  <dd
                    className={cn(
                      "tabular text-lg font-semibold",
                      extraHi > 0 && "text-warn",
                    )}
                  >
                    {extraHi <= 0
                      ? "no change"
                      : `+${usd(Math.max(0, extraLo))}–${usd(extraHi)}`}
                  </dd>
                  <dd className="text-xs text-muted">
                    today {usd(m.duty_today_lo_usd)}
                    {m.orders_unknown
                      ? ` · ${m.orders_unknown} orders with no known rate left out`
                      : ""}
                  </dd>
                </div>
              );
            })}
          </dl>
          <p className="mt-2 text-xs text-muted">{exposure.notes.join(" ")}</p>
        </div>
      ) : null}
    </Card>
  );
}
