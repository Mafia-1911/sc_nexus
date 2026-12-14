import Link from "next/link";
import { Suspense } from "react";

import { DataBadge } from "@/components/data-badge";
import { PrintButton } from "@/components/print-button";
import { api } from "@/lib/api/server";
import { brandName, titled } from "@/lib/brand";
import { SCENARIOS } from "@/lib/scenario";
import { readTrack } from "@/lib/tracking";
import { fmt } from "@/lib/utils";

export const generateMetadata = () => titled("Carbon statement");

type Params = Promise<{ token: string }>;

const kg = (v: number) => (v >= 1000 ? `${fmt(v / 1000, 2)} t` : `${fmt(v, 1)} kg`);

function Unavailable({ why }: { why: string }) {
  return (
    <div className="mx-auto max-w-xl px-4 py-16 text-center" data-testid="carbon-invalid">
      <h1 className="text-xl font-semibold">This statement is not available</h1>
      <p className="mt-2 text-muted">{why} Ask the shipper for a new link.</p>
    </div>
  );
}

/** F-5 carbon passport (A-153): CO2e per leg for one shipment, printable, behind the same signed
 *  read-only link as tracking. */
async function Statement({ params }: { params: Params }) {
  const { token } = await params;
  const claim = await readTrack(token);
  if (!claim) return <Unavailable why="It has expired or was not issued by this site." />;
  const client = await api();
  const [{ data }, brand] = await Promise.all([
    client.GET("/api/v1/shipments/{shipment_id}/carbon", { params: { path: { shipment_id: claim.sid }, query: { scenario: claim.sc } } }),
    brandName(),
  ]);
  if (!data) return <Unavailable why="The shipment is no longer available." />;
  const c = data.data;
  const scenario = SCENARIOS.find((x) => x.key === claim.sc)?.label ?? claim.sc;
  const top = Math.max(...Object.values(c.by_mode), 1);
  return (
    <article className="mx-auto flex max-w-3xl flex-col gap-5 px-4 pb-16 pt-6 sm:px-6 print:max-w-none print:p-0" data-testid="carbon-page">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <p className="text-xs uppercase tracking-wider text-muted">Shipment carbon statement · shared by a {brand} user</p>
          <h1 className="text-2xl font-semibold tracking-tight">{c.reference}</h1>
        </div>
        <div className="flex items-center gap-2">
          <PrintButton />
          <DataBadge mode={data.meta.mode} sources={data.meta.sources} asOf={data.meta.as_of} modes={data.meta.modes} />
        </div>
      </div>
      <p className="rounded-[var(--radius-control)] border border-border bg-surface/80 px-3 py-2 text-xs text-muted">
        Demo scenario &ldquo;{scenario}&rdquo;: the companies and this shipment are fictional. The distances and emission factors are real sources (DESNZ 2026 freight factors, Eurostat sea network).
      </p>
      <section className="grid gap-3 sm:grid-cols-3">
        <div className="rounded-[var(--radius-card)] border border-border bg-surface/85 p-4 sm:col-span-1">
          <p className="text-xs text-muted">Total, door to door</p>
          <p className="tabular text-3xl font-semibold tracking-tight text-primary" data-testid="carbon-total">
            {kg(c.co2e_kg)} <span className="text-base font-normal text-muted">CO2e</span>
          </p>
        </div>
        <div className="rounded-[var(--radius-card)] border border-border bg-surface/85 p-4">
          <p className="text-xs text-muted">Per TEU</p>
          <p className="tabular text-3xl font-semibold tracking-tight">{kg(c.kg_per_teu)}</p>
          <p className="text-xs text-muted">{c.teu_basis}</p>
        </div>
        <div className="rounded-[var(--radius-card)] border border-border bg-surface/85 p-4">
          <p className="text-xs text-muted">Intensity</p>
          <p className="tabular text-3xl font-semibold tracking-tight">
            {fmt(c.g_per_tkm, 1)} <span className="text-base font-normal text-muted">g / t·km</span>
          </p>
          <p className="text-xs text-muted">
            {fmt(c.tkm, 0)} t·km at {fmt(c.tonnes, 0)} t cargo
          </p>
        </div>
      </section>
      <section className="rounded-[var(--radius-card)] border border-border bg-surface/85 p-4">
        <h2 className="text-sm font-semibold">By mode</h2>
        <ul className="mt-2 flex flex-col gap-1.5 text-sm">
          {Object.entries(c.by_mode).map(([mode, v]) => (
            <li key={mode} className="grid grid-cols-[4rem_1fr_6rem] items-center gap-2">
              <span className="capitalize">{mode}</span>
              <span className="h-2 rounded-full bg-primary/80" style={{ width: `${Math.max(2, (v / top) * 100)}%` }} aria-hidden />
              <span className="tabular text-right">
                {kg(v)} <span className="text-xs text-muted">({fmt((v / Math.max(c.co2e_kg, 1e-9)) * 100, 0)} %)</span>
              </span>
            </li>
          ))}
        </ul>
      </section>
      <section className="rounded-[var(--radius-card)] border border-border bg-surface/85 p-4">
        <h2 className="text-sm font-semibold">Legs</h2>
        <div className="mt-2 overflow-x-auto">
          <table className="w-full min-w-[620px] text-sm" data-testid="carbon-legs">
            <thead>
              <tr className="text-left text-xs text-muted">
                <th className="py-1 pr-2 font-medium">Leg</th>
                <th className="py-1 pr-2 font-medium">Distance</th>
                <th className="py-1 pr-2 font-medium">Factor (kg CO2e / t·km)</th>
                <th className="py-1 text-right font-medium">CO2e</th>
              </tr>
            </thead>
            <tbody>
              {c.legs.map((l) => (
                <tr key={l.seq} className="border-t border-border align-top">
                  <td className="py-1.5 pr-2">
                    <span className="font-medium capitalize">{l.mode}</span> {l.from_name} → {l.to_name}
                  </td>
                  <td className="py-1.5 pr-2">
                    <span className="tabular">{fmt(l.km, 0)} km</span>
                    <span className="block text-xs text-muted">{l.distance_basis}</span>
                  </td>
                  <td className="py-1.5 pr-2">
                    <span className="tabular">{l.factor.value.toFixed(5)}</span>
                    <span className="block text-xs text-muted">
                      {l.factor.label} · DESNZ {l.factor.year}, {l.factor.scope} ({l.factor.source})
                      {l.factor.note ? ` · ${l.factor.note}` : ""}
                    </span>
                  </td>
                  <td className="tabular whitespace-nowrap py-1.5 text-right">{kg(l.co2e_kg)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
      <section className="rounded-[var(--radius-card)] border border-border bg-surface/85 p-4 text-sm">
        <h2 className="font-semibold">Method</h2>
        <p className="mt-1 text-muted">{c.method}</p>
        <h3 className="mt-3 font-semibold">Not included</h3>
        <ul className="mt-1 list-disc pl-5 text-muted">
          {c.excluded.map((x) => (
            <li key={x}>{x}</li>
          ))}
        </ul>
      </section>
      <p className="text-center text-xs text-muted print:hidden">
        <Link href={`/track/${token}`} className="text-primary underline">
          Back to tracking
        </Link>
      </p>
    </article>
  );
}

export default function CarbonPage({ params }: { params: Params }) {
  return (
    <Suspense fallback={<div role="status" aria-label="Loading" className="skeleton spin mx-auto mt-10 h-80 max-w-3xl" />}>
      <Statement params={params} />
    </Suspense>
  );
}
