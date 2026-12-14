import { connection } from "next/server";
import { Suspense } from "react";

import { ErrorNote } from "@/components/kpi-strip";
import { Provenance } from "@/components/data-badge";
import { HeatImage } from "@/components/quality/heat-image";
import { QualityInspector, type EngineStatus } from "@/components/quality/quality-inspector";
import { QualityLab, type Summary } from "@/components/quality/quality-lab";
import { Card, CardFooter, CardHeader } from "@/components/ui/card";
import { api, apiBase, apiHeaders } from "@/lib/api/server";
import { titled } from "@/lib/brand";
import { currentScenario } from "@/lib/scenario";

export const generateMetadata = () => titled("Quality Lab");

async function Lab() {
  const scenario = await currentScenario();
  const client = await api();
  if (!scenario) return <RealQuality />;
  const query = { scenario };
  const [summary, lots, lines, gallery] = await Promise.all([
    client.GET("/api/v1/quality/summary", { params: { query } }),
    client.GET("/api/v1/quality/batches", { params: { query } }),
    client.GET("/api/v1/quality/lines", { params: { query } }),
    client.GET("/api/v1/quality/gallery", { params: { query: { category: "stitch", limit: 24 } } }),
  ]);
  if (!summary.data || !lots.data || !lines.data || !gallery.data) return <ErrorNote what="quality data" />;
  return (
    <>
      <QualityLab
        key={scenario}
        summary={summary.data.data as unknown as Summary}
        lots={lots.data.data}
        lines={lines.data.data}
        gallery={gallery.data.data}
        scenario={scenario}
        meta={lots.data.meta}
      />
      <ZeroShotSection />
    </>
  );
}

/** Is the optional WinCLIP engine on the API host? 501 (not installed, or CPORTAL_C5_LIVE=0
 *  on the 512 MB host), 404 (an API without the router) or a timeout all mean "samples only". */
async function engineStatus(): Promise<EngineStatus> {
  await connection();
  try {
    const res = await fetch(`${apiBase()}/api/v1/quality/zero-shot/info`, {
      headers: apiHeaders(),
      cache: "no-store",
      signal: AbortSignal.timeout(8000),
    });
    if (!res.ok) {
      const body = (await res.json().catch(() => null)) as { detail?: unknown } | null;
      return { available: false, note: typeof body?.detail === "string" ? body.detail : undefined };
    }
    const body = (await res.json()) as { data?: { device?: string } };
    return { available: true, device: body.data?.device };
  } catch {
    return { available: false };
  }
}

async function ZeroShot() {
  return <QualityInspector engine={await engineStatus()} />;
}

/** The teammate's Universal Quality AI (origin/main c9d3bfb, merged in A-160). */
function ZeroShotSection() {
  return (
    <section className="mt-6 flex flex-col gap-3" aria-labelledby="zero-shot-heading">
      <div>
        <h2 id="zero-shot-heading" className="text-base font-semibold tracking-tight">
          Zero-shot inspector (WinCLIP, Universal Quality AI)
        </h2>
        <p className="mt-0.5 text-xs text-muted">
          A teammate&apos;s extension (The_vintage_coder): WinCLIP scores a product image for defects with no training
          images of that product, and shows where it looks wrong. Assistive only: a person decides.
        </p>
      </div>
      <Suspense fallback={<div role="status" aria-label="Loading" className="skeleton spin h-[520px] w-full" />}>
        <ZeroShot />
      </Suspense>
    </section>
  );
}

/** Real data (A-111): no plant publishes its QC lots, so only the real public images show. */
async function RealQuality() {
  const client = await api();
  const { data } = await client.GET("/api/v1/quality/gallery", { params: { query: { limit: 24 } } });
  const items = data?.data ?? [];
  return (
    <div className="flex flex-col gap-4" data-testid="quality-real">
      <Card>
        <CardHeader
          title="No real inspection lots"
          subtitle="Lots, lines and SPC need a plant's own QC data, which no Bangladeshi factory publishes. Pick a synthetic scenario in the top bar to see them. Below: the anomaly model on real public images (MVTec AD, StitchNet), with heatmaps."
        />
      </Card>
      <Card>
        <CardHeader title="Model on real public images" subtitle={`${items.length} images · red = where the model sees an anomaly`} />
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-6" data-testid="gallery">
          {items.map((it) => (
            <HeatImage key={it.id} item={it as Parameters<typeof HeatImage>[0]["item"]} opacity={0.55} />
          ))}
        </div>
        {data ? (
          <CardFooter>
            <Provenance meta={data.meta} />
          </CardFooter>
        ) : null}
      </Card>
      <ZeroShotSection />
    </div>
  );
}

export default function QualityLabPage() {
  return (
    <>
      <h1 className="mb-1 text-xl font-semibold tracking-tight">Quality Lab</h1>
      <p className="mb-4 text-sm text-muted">
        Is this lot OK, and what does a bad lot cost us? Anomaly heatmaps guide the inspectors, ISO 2859-1 decides the lot,
        and a failed lot becomes orders at risk with costed options.
      </p>
      <Suspense fallback={<div role="status" aria-label="Loading" className="skeleton spin h-[600px] w-full" />}>
        <Lab />
      </Suspense>
    </>
  );
}
