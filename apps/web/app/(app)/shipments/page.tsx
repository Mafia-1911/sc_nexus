import Link from "next/link";
import { Suspense } from "react";

import { CopyLink } from "@/components/copy-link";
import { DataBadge } from "@/components/data-badge";
import { ErrorNote } from "@/components/kpi-strip";
import { Card, CardHeader } from "@/components/ui/card";
import { api } from "@/lib/api/server";
import { titled } from "@/lib/brand";
import { currentScenario } from "@/lib/scenario";
import { signTrack } from "@/lib/tracking";
import { dhakaTime, fmt } from "@/lib/utils";

export const generateMetadata = () => titled("Shipments");

type Driver = { label: string; hours: number };

async function ShipmentList() {
  const scenario = await currentScenario();
  if (!scenario) {
    return (
      <Card>
        <p className="text-sm text-muted" data-testid="shipments-real">
          Shipments belong to the scenarios (fictional exporters and buyers): real data has no order book. Pick a scenario in the top bar to see its
          shipments, their door-to-door arrival estimates and the links you can send to a buyer.
        </p>
      </Card>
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
      <Suspense fallback={<div className="skeleton h-80 w-full" />}>
        <ShipmentList />
      </Suspense>
    </>
  );
}
