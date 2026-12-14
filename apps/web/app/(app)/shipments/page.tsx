import Link from "next/link";
import { Suspense } from "react";

import { CopyLink } from "@/components/copy-link";
import { DataBadge } from "@/components/data-badge";
import { ErrorNote } from "@/components/kpi-strip";
import { EstimateForm, type PlaceOption, type ShipOption } from "@/components/shipments/estimate-form";
import { Card, CardHeader } from "@/components/ui/card";
import { api } from "@/lib/api/server";
import { titled } from "@/lib/brand";
import { currentScenario } from "@/lib/scenario";
import { signTrack } from "@/lib/tracking";
import { dhakaTime, fmt } from "@/lib/utils";

export const generateMetadata = () => titled("Shipments");

type Driver = { label: string; hours: number };

/** Ships still to berth first (soonest first), then those alongside (latest first). */
function berthOrder(ships: ShipOption[], now = Date.now()): ShipOption[] {
  const t = (s: ShipOption) => Date.parse(s.berth_p50 ?? "");
  const coming = ships.filter((s) => t(s) >= now).sort((a, b) => t(a) - t(b));
  const alongside = ships.filter((s) => t(s) < now).sort((a, b) => t(b) - t(a));
  return [...coming, ...alongside];
}

/** Real data has no order book: the user describes a shipment instead (A-159). Ships come from
 *  today's Chattogram list with their berth estimates; destinations from C3's places. */
async function Estimator() {
  const client = await api();
  const [ships, places] = await Promise.all([
    client.GET("/api/v1/ships", { params: { query: { scenario: "", limit: 300 } } }),
    client.GET("/api/v1/routes/places"),
  ]);
  if (!ships.data || !places.data) return <ErrorNote what="ships and places" />;
  const options: ShipOption[] = ships.data.data.ships
    .filter((s) => s.status !== "departed")
    .map((s) => {
      const berthed = s.status === "at_berth" && s.berth_ts;
      return {
        id: s.call_id,
        name: s.name ?? `MMSI ${s.mmsi}`,
        status: s.status,
        berth_p50: berthed ? s.berth_ts! : (s.dock_estimate ?? null),
        berth_p90: berthed ? s.berth_ts! : (s.dock_p90 ?? s.dock_estimate ?? null),
      };
    })
    .filter((s) => s.berth_p50);
  const dests: PlaceOption[] = (places.data.data as { key: string; name: string; kind: string }[])
    .filter((p) => p.kind !== "port")
    .map((p) => ({ key: p.key, name: p.name }));
  return <EstimateForm ships={berthOrder(options)} places={dests} />;
}

async function ShipmentList() {
  const scenario = await currentScenario();
  if (!scenario) {
    return (
      <div className="flex flex-col gap-4">
        <Estimator />
        <Card>
          <p className="text-sm text-muted" data-testid="shipments-real">
            Real data has no order book, so there is no list of your shipments here yet: estimate one above. The scenarios (top bar) carry fictional
            exporters and buyers with open shipments, door-to-door estimates and links you can send to a buyer.
          </p>
        </Card>
      </div>
    );
  }
  const client = await api();
  const { data } = await client.GET("/api/v1/shipments", { params: { query: { active: true, limit: 60 } } });
  if (!data) return <ErrorNote what="shipments" />;
  const rows = data.data.filter((s) => s.door_eta);
  const links = await Promise.all(rows.map((s) => signTrack({ sid: s.id, sc: scenario })));
  return (
    <Card>
      <CardHeader
        title="Open shipments"
        subtitle="Door-to-door arrival from the Nexus Monte Carlo; send a buyer a read-only link to one shipment (valid 30 days, no account needed)"
        aside={<DataBadge mode={data.meta.mode} sources={data.meta.sources} asOf={data.meta.as_of} modes={data.meta.modes} />}
      />
      <div className="overflow-x-auto">
        <table className="w-full min-w-[860px] text-sm" data-testid="shipments">
          <thead>
            <tr className="text-left text-xs text-muted">
              <th className="py-1 pr-3 font-medium">Shipment</th>
              <th className="px-2 py-1 font-medium">Modes</th>
              <th className="px-2 py-1 font-medium">Arrives (P50)</th>
              <th className="px-2 py-1 font-medium">80 % window</th>
              <th className="px-2 py-1 font-medium">On time</th>
              <th className="px-2 py-1 font-medium">Main driver</th>
              <th className="px-2 py-1 font-medium">Buyer link · carbon</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((s, i) => {
              const eta = s.door_eta!;
              const driver = ((eta.drivers ?? []) as Driver[])[0];
              const link = links[i];
              return (
                <tr key={s.id} className="border-t border-border">
                  <td className="py-1.5 pr-3 font-medium">
                    {s.reference} <span className="text-xs font-normal text-muted">{s.status.replace("_", " ")}</span>
                  </td>
                  <td className="px-2 text-xs text-muted">{(s.mode_chain as string[]).join(" → ")}</td>
                  <td className="tabular px-2">{dhakaTime(eta.p50)}</td>
                  <td className="tabular px-2 text-xs text-muted">
                    {dhakaTime(eta.p10)} – {dhakaTime(eta.p90)}
                  </td>
                  <td className="tabular px-2">{eta.on_time_prob != null ? `${fmt(eta.on_time_prob * 100)} %` : "—"}</td>
                  <td className="px-2 text-xs text-muted">{driver ? `${driver.label} (+${fmt(driver.hours, 0)} h)` : "—"}</td>
                  <td className="px-2">
                    {link ? (
                      <span className="flex items-center gap-2">
                        <CopyLink path={`/track/${link}`} />
                        <Link href={`/track/${link}`} target="_blank" className="text-xs text-primary underline" data-testid="open-track-link">
                          open
                        </Link>
                        <Link href={`/track/${link}/carbon`} target="_blank" className="text-xs text-primary underline" data-testid="open-carbon-link">
                          CO2e
                        </Link>
                      </span>
                    ) : (
                      <span className="text-xs text-muted">off (no AUTH_SECRET)</span>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <p className="mt-2 text-xs text-muted">
        On-time chances run low in the scenarios: their synthetic due dates sit only hours after the planned arrival (an artefact of the generator,
        noted in the door-ETA model card).
      </p>
    </Card>
  );
}

export default function ShipmentsPage() {
  return (
    <>
      <h1 className="mb-1 text-xl font-semibold tracking-tight">Shipments</h1>
      <p className="mb-4 text-sm text-muted">When will each shipment reach the buyer&apos;s door, and what is holding it up?</p>
      <Suspense fallback={<div role="status" aria-label="Loading" className="skeleton spin h-80 w-full" />}>
        <ShipmentList />
      </Suspense>
    </>
  );
}
