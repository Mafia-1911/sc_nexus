import { Suspense } from "react";

import { loadSnapshot } from "@/app/(app)/ports/actions";
import { Glossary } from "@/components/glossary";
import { ErrorNote } from "@/components/kpi-strip";
import { PortLive } from "@/components/port-live";
import { GateFlows } from "@/components/ports/gate-flows";
import { PortView } from "@/components/ports/port-view";
import { SarPanel } from "@/components/ports/sar-panel";
import { ScenarioPort } from "@/components/ports/scenario-port";
import { ShipsTable } from "@/components/ships-table";
import { Card, CardHeader } from "@/components/ui/card";
import { VesselMap } from "@/components/vessel-map";
import { titled } from "@/lib/brand";
import { currentScenario } from "@/lib/scenario";

export const generateMetadata = () => titled("Ports & Vessels");

function Skeleton({ h = "h-40" }: { h?: string }) {
  return <div role="status" aria-label="Loading" className={`skeleton spin ${h} w-full`} />;
}

/** C4's model, replayed on the real GFW port visits it was trained on (real data only). */
async function C4Model() {
  const latest = await loadSnapshot("BDCGP");
  if (!latest.data) return <ErrorNote what="C4 predictions" />;
  const actual = latest.data.forecast.history as [string, number][];
  return <PortView locode="BDCGP" initial={latest.data} actual={actual} />;
}

/** One data source per view (A-111). Its own order, unlike the Control Tower (feedback
 *  2026-12-15): the model's snapshot, port KPIs and queue forecast first, the ship lists
 *  (collapsed) next, the satellite passes, and the live map with yards and gates last. */
async function Ports() {
  const scenario = await currentScenario();
  if (scenario) {
    return (
      <div className="flex flex-col gap-4">
        <Suspense fallback={<Skeleton h="h-72" />}>
          <ScenarioPort scenario={scenario} />
        </Suspense>
        <Suspense fallback={<Skeleton />}>
          <ShipsTable scenario={scenario} rows={10} />
        </Suspense>
        <Suspense fallback={<Skeleton h="h-56" />}>
          <SarPanel />
        </Suspense>
        <Card>
          <CardHeader title="Chattogram outer anchorage" subtitle="The scenario's simulated port: vessels at anchor, moored and under way" />
          <VesselMap scenario={scenario} />
        </Card>
        <Glossary />
      </div>
    );
  }
  return (
    <div className="flex flex-col gap-4">
      <section className="flex flex-col gap-2" data-testid="c4-model">
        <h2 className="text-base font-semibold tracking-tight">Dwell and queue model · snapshot and 14-day queue forecast</h2>
        <p className="text-sm text-muted">
          C4 as evaluated on real Global Fishing Watch port visits (its time-based holdout to 7 Sep 2026). It is retrained
          on CPA&apos;s schedule as our polling history grows; until then it describes that period, not today. Today&apos;s
          ships and the live map are further down.
        </p>
        <Suspense fallback={<Skeleton h="h-96" />}>
          <C4Model />
        </Suspense>
      </section>
      <Suspense fallback={<Skeleton />}>
        <ShipsTable scenario={scenario} rows={10} />
      </Suspense>
      <Suspense fallback={<Skeleton h="h-56" />}>
        <SarPanel />
      </Suspense>
      <Suspense fallback={<Skeleton h="h-96" />}>
        <PortLive layout="stacked" />
      </Suspense>
      <Suspense fallback={<Skeleton h="h-56" />}>
        <GateFlows />
      </Suspense>
      <Glossary />
    </div>
  );
}

export default function PortsPage() {
  return (
    <>
      <h1 className="mb-1 text-xl font-semibold tracking-tight">Ports &amp; Vessels · Chattogram</h1>
      <p className="mb-4 text-sm text-muted">
        How long ships stay and how the queue will move, then who is waiting, alongside or coming, seen from space and
        on the map.
      </p>
      <Suspense fallback={<Skeleton h="h-[600px]" />}>
        <Ports />
      </Suspense>
    </>
  );
}
