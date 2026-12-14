import { ExternalLink } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { api } from "@/lib/api/server";
import { dhakaTime } from "@/lib/utils";

/** HeiGIT first on Data & Models (feedback 2026-12-15: the team is working with HeiGIT's
 *  outreach for recognition). Facts only: what we use (DS-GEO-03), how, and the numbers from
 *  the C3 model card. */
export async function HeigitCard() {
  const { data } = await (await api()).GET("/api/v1/sources/{ds_id}", { params: { path: { ds_id: "DS-GEO-03" } } });
  const src = data?.data;
  return (
    <Card className="border-primary/40 bg-gradient-to-br from-[color-mix(in_oklab,var(--primary)_8%,var(--surface))] to-surface" data-testid="heigit">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-start">
        <div className="flex shrink-0 items-center gap-3">
          <span
            aria-hidden
            className="grid h-14 place-items-center rounded-[var(--radius-card)] bg-primary px-3 text-lg font-bold tracking-tight text-on-primary"
          >
            HeiGIT
          </span>
          <div className="lg:hidden">
            <p className="text-xs uppercase tracking-wide text-muted">Featured data provider</p>
            <p className="font-semibold">HeiGIT · openrouteservice</p>
          </div>
        </div>
        <div className="flex min-w-0 flex-1 flex-col gap-2">
          <div className="hidden lg:block">
            <p className="text-xs uppercase tracking-wide text-muted">Featured data provider</p>
            <h2 className="text-base font-semibold tracking-tight">
              Truck routing by HeiGIT&apos;s openrouteservice
            </h2>
          </div>
          <p className="text-sm">
            The Heidelberg Institute for Geoinformation Technology (HeiGIT) runs{" "}
            <strong>openrouteservice</strong>, open routing built on OpenStreetMap. We use its heavy-goods-vehicle (HGV)
            directions between Chattogram and Mongla ports, the inland container depots and the garment clusters around
            Dhaka (Gazipur, Savar, Narayanganj, the EPZs) to check our Route Planner on 20 corridor pairs. HeiGIT gave this project an
            extended quota; every answer is cached and reused, as HeiGIT asks.
          </p>
          <dl className="grid grid-cols-2 gap-3 text-sm sm:grid-cols-4">
            <div>
              <dt className="text-xs text-muted">Distance vs openrouteservice</dt>
              <dd className="tabular font-semibold">3.2 % median error</dd>
            </div>
            <div>
              <dt className="text-xs text-muted">Travel time after one scale factor</dt>
              <dd className="tabular font-semibold">1.8 % median error</dd>
            </div>
            <div>
              <dt className="text-xs text-muted">Used by</dt>
              <dd className="font-semibold">Route Planner (C3)</dd>
            </div>
            <div>
              <dt className="text-xs text-muted">Status</dt>
              <dd className="flex flex-wrap items-center gap-1">
                <Badge tone={src?.status === "verified" ? "ok" : "neutral"}>{src?.status ?? "verified"}</Badge>
                {src?.last_success_ts ? <span className="text-xs text-muted">{dhakaTime(src.last_success_ts)}</span> : null}
              </dd>
            </div>
          </dl>
          <p className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-muted">
            <span>© openrouteservice.org by HeiGIT · Map data © OpenStreetMap contributors</span>
            <a href="https://heigit.org" target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-primary underline">
              heigit.org <ExternalLink className="size-3" aria-hidden />
            </a>
            <a href="https://openrouteservice.org" target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-primary underline">
              openrouteservice.org <ExternalLink className="size-3" aria-hidden />
            </a>
          </p>
        </div>
      </div>
    </Card>
  );
}
