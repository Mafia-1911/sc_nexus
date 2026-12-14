import { CheckCircle2, CircleDashed, PackageCheck } from "lucide-react";
import Link from "next/link";
import { Suspense } from "react";

import { DataBadge } from "@/components/data-badge";
import { api } from "@/lib/api/server";
import { brandName, titled } from "@/lib/brand";
import { SCENARIOS } from "@/lib/scenario";
import { readTrack } from "@/lib/tracking";
import { dhakaTime, fmt } from "@/lib/utils";

export const generateMetadata = () => titled("Shipment tracking");

type Params = Promise<{ token: string }>;
type Leg = {
  seq: number;
  mode: string;
  from_name?: string | null;
  to_name?: string | null;
  planned_dep?: string | null;
  planned_arr?: string | null;
  actual_dep?: string | null;
  actual_arr?: string | null;
};
type Item = { label: string; hours: number };

function Unavailable({ why }: { why: string }) {
  return (
    <div className="mx-auto max-w-xl px-4 py-16 text-center" data-testid="track-invalid">
      <h1 className="text-2xl font-semibold tracking-tight">This tracking link does not work</h1>
      <p className="mt-2 text-muted">{why} Ask the shipper for a new link.</p>
    </div>
  );
}

async function Tracking({ params }: { params: Params }) {
  const { token } = await params;
  const claim = await readTrack(token);
  if (!claim) return <Unavailable why="It has expired or was not issued by this site." />;
  const client = await api();
  const [{ data }, brand] = await Promise.all([
    client.GET("/api/v1/shipments/{shipment_id}", { params: { path: { shipment_id: claim.sid }, query: { scenario: claim.sc } } }),
    brandName(),
  ]);
  if (!data) return <Unavailable why="The shipment is no longer available." />;
  const s = data.data;
  const eta = s.door_eta;
  const legs = (s.legs as unknown as Leg[]) ?? [];
  const holds = ((eta?.holds ?? []) as Item[]).filter((h) => h.hours >= 1);
  const drivers = ((eta?.drivers ?? []) as Item[]).filter((d) => d.hours >= 1).slice(0, 3);
  const scenario = SCENARIOS.find((x) => x.key === claim.sc)?.label ?? claim.sc;
  return (
    <div className="mx-auto flex max-w-3xl flex-col gap-5 px-4 pb-16 pt-6 sm:px-6" data-testid="track-page">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <p className="text-xs uppercase tracking-wider text-muted">Shipment tracking · shared by a {brand} user</p>
          <h1 className="text-2xl font-semibold tracking-tight">{s.reference}</h1>
        </div>
        <DataBadge mode={data.meta.mode} sources={data.meta.sources} asOf={eta?.as_of ?? data.meta.as_of} modes={data.meta.modes} />
      </div>
      <p className="rounded-[var(--radius-control)] border border-border bg-surface/80 px-3 py-2 text-xs text-muted">
        Demo scenario &ldquo;{scenario}&rdquo;: the companies and this shipment are fictional; the model behind the estimate is the real one.
      </p>
      {eta ? (
        <section className="grid gap-3 sm:grid-cols-3">
          <div className="rounded-[var(--radius-card)] border border-border bg-surface/85 p-4 sm:col-span-2">
            <p className="text-xs text-muted">Expected at the door</p>
            <p className="tabular text-3xl font-semibold tracking-tight text-primary" data-testid="track-eta">
              {dhakaTime(eta.p50)}
            </p>
            <p className="mt-1 text-sm text-muted">
              8 in 10 chance between {dhakaTime(eta.p10)} and {dhakaTime(eta.p90)}
            </p>
          </div>
          <div className="rounded-[var(--radius-card)] border border-border bg-surface/85 p-4">
            <p className="text-xs text-muted">On time{eta.due ? ` (due ${dhakaTime(eta.due)})` : ""}</p>
            <p className="tabular text-3xl font-semibold tracking-tight">{eta.on_time_prob != null ? `${fmt(eta.on_time_prob * 100)} %` : "—"}</p>
          </div>
        </section>
      ) : (
        <p className="text-sm text-muted">No arrival estimate yet.</p>
      )}
      {holds.length || drivers.length ? (
        <section className="rounded-[var(--radius-card)] border border-border bg-surface/85 p-4">
          <h2 className="text-sm font-semibold">What the estimate allows for</h2>
          <ul className="mt-2 flex flex-col gap-1 text-sm">
            {holds.map((h) => (
              <li key={`h-${h.label}`} className="text-warn">
                {h.label}: about {fmt(h.hours, 0)} h of delay
              </li>
            ))}
            {drivers.map((d) => (
              <li key={`d-${d.label}`} className="text-muted">
                {d.label}: {fmt(d.hours, 0)} h
              </li>
            ))}
          </ul>
        </section>
      ) : null}
      <section className="rounded-[var(--radius-card)] border border-border bg-surface/85 p-4">
        <h2 className="text-sm font-semibold">Route</h2>
        <ol className="mt-3 flex flex-col gap-3" data-testid="track-legs">
          {legs.map((leg) => {
            const done = Boolean(leg.actual_arr);
            const moving = Boolean(leg.actual_dep) && !done;
            const Icon = done ? CheckCircle2 : moving ? PackageCheck : CircleDashed;
            return (
              <li key={leg.seq} className="flex gap-3 text-sm">
                <Icon className={done ? "mt-0.5 size-4 text-ok" : moving ? "mt-0.5 size-4 text-primary" : "mt-0.5 size-4 text-muted"} aria-hidden />
                <div>
                  <p>
                    <span className="font-medium capitalize">{leg.mode}</span> {leg.from_name ?? "—"} → {leg.to_name ?? "—"}
                    {moving ? <span className="ml-2 text-xs text-primary">under way</span> : null}
                  </p>
                  <p className="tabular text-xs text-muted">
                    {done ? "arrived " : "planned "}
                    {dhakaTime(leg.actual_dep ?? leg.planned_dep)} → {dhakaTime(leg.actual_arr ?? leg.planned_arr)}
                  </p>
                </div>
              </li>
            );
          })}
        </ol>
      </section>
      <p className="text-center text-sm">
        <Link href={`/track/${token}/carbon`} className="text-primary underline" data-testid="carbon-link">
          Carbon statement for this shipment (CO2e per leg, printable)
        </Link>
      </p>
      <p className="text-center text-xs text-muted">Read-only link, valid for 30 days from when it was shared. Estimates refresh every 15 minutes.</p>
    </div>
  );
}

export default function TrackPage({ params }: { params: Params }) {
  return (
    <Suspense fallback={<div role="status" aria-label="Loading" className="skeleton spin mx-auto mt-10 h-80 max-w-3xl" />}>
      <Tracking params={params} />
    </Suspense>
  );
}
