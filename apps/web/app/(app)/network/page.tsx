import Link from "next/link";
import { Suspense } from "react";

import { ErrorNote } from "@/components/kpi-strip";
import { TradeNetworkView } from "@/components/network/trade-network";
import { NetworkWorkbench } from "@/components/network/workbench";
import { api } from "@/lib/api/server";
import { titled } from "@/lib/brand";
import { cn } from "@/lib/utils";
import type { Metric } from "@/lib/c1";
import { currentScenario } from "@/lib/scenario";

export const generateMetadata = () => titled("Supplier Network");

type Params = Promise<{
  industry?: string;
  metric?: string;
  node?: string;
  view?: string;
}>;

const METRIC_KEYS: Metric[] = ["dominance", "downstream", "tts_gap", "risk"];

/** Real data (UN Comtrade mirror flows) or, in a scenario, the firm-level synthetic network. */
function ViewTabs({ view }: { view: "trade" | "scenario" }) {
  const tabs = [
    {
      key: "scenario",
      href: "/network",
      label: "Scenario network (fictional firms)",
    },
    {
      key: "trade",
      href: "/network?view=trade",
      label: "Real trade network (UN Comtrade)",
    },
  ] as const;
  return (
    <nav
      aria-label="Network view"
      className="mb-4 flex flex-wrap gap-2 text-xs"
    >
      {tabs.map((t) => (
        <Link
          key={t.key}
          href={t.href}
          aria-current={t.key === view ? "page" : undefined}
          className={cn(
            "rounded-full border px-3 py-1",
            t.key === view
              ? "border-primary bg-primary text-on-primary"
              : "border-border text-muted hover:text-text",
          )}
        >
          {t.label}
        </Link>
      ))}
    </nav>
  );
}

async function TradeNetwork() {
  const client = await api();
  const res = await client.GET("/api/v1/trade-network");
  if (!res.data) return <ErrorNote what="the trade network" />;
  return <TradeNetworkView net={res.data.data} meta={res.data.meta} />;
}

async function Network({ searchParams }: { searchParams: Params }) {
  const params = await searchParams;
  const scenario = await currentScenario();
  if (!scenario) return <TradeNetwork />;
  if (params.view === "trade") {
    return (
      <>
        <ViewTabs view="trade" />
        <TradeNetwork />
      </>
    );
  }
  const industry =
    params.industry === "garments" || params.industry === "pharma"
      ? params.industry
      : null;
  const metric = METRIC_KEYS.includes(params.metric as Metric)
    ? (params.metric as Metric)
    : "dominance";
  const client = await api();
  const query = { scenario, ...(industry ? { industry } : {}) };
  const [graph, critical] = await Promise.all([
    client.GET("/api/v1/graph", { params: { query } }),
    client.GET("/api/v1/graph/critical", {
      params: { query: { ...query, metric, limit: 15 } },
    }),
  ]);
  if (!graph.data || !critical.data)
    return <ErrorNote what="the supply network" />;
  const node =
    params.node && graph.data.data.nodes.some((n) => n.id === params.node)
      ? params.node
      : null;
  const nodeDetail = node
    ? await client.GET("/api/v1/graph/nodes/{node_id}", {
        params: { path: { node_id: node }, query: { scenario } },
      })
    : null;
  return (
    <>
      <ViewTabs view="scenario" />
      <NetworkWorkbench
        key={`${scenario}:${industry}:${metric}:${node ?? ""}`}
        graph={graph.data.data}
        meta={graph.data.meta}
        critical={critical.data.data}
        scenario={scenario}
        industry={industry}
        metric={metric}
        initialDetail={nodeDetail?.data?.data ?? null}
      />
    </>
  );
}

export default function SupplierNetworkPage({
  searchParams,
}: {
  searchParams: Params;
}) {
  return (
    <>
      <h1 className="mb-1 text-xl font-semibold tracking-tight">
        Supplier Network
      </h1>
      <p className="mb-4 text-sm text-muted">
        Where are we fragile? Which countries Bangladesh&apos;s garment and
        pharma inputs come from (real trade data), and in a scenario the single
        points of failure among firms and what a disruption does to open orders.
      </p>
      <Suspense
        fallback={
          <div
            role="status"
            aria-label="Loading"
            className="skeleton spin h-[640px] w-full"
          />
        }
      >
        <Network searchParams={searchParams} />
      </Suspense>
    </>
  );
}
