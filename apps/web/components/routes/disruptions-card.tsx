import { CloudLightning } from "lucide-react";

import { DataBadge } from "@/components/data-badge";
import { Card, CardHeader } from "@/components/ui/card";
import type { Place, RouteResult } from "@/lib/c3";
import { dhakaTime, fmt } from "@/lib/utils";

type Blocked = { label: string; place: string; type: string; start: string; end?: string | null; p50_h: number; prob: number; modes: string[] };

const MODE_WORDS: Record<string, string> = { transfer: "gate", road: "trucks", rail: "trains", barge: "barges" };

/** Open stoppage events at the planner's places (A-148): what holds the cargo and where. */
export function DisruptionsCard({
  result,
  places,
  onReplan,
  pending,
}: {
  result: RouteResult;
  places: Place[];
  onReplan: (origin: string) => void;
  pending: boolean;
}) {
  const events = (result.disruptions ?? []) as unknown as Blocked[];
  if (!events.length) return null;
  const name = (k: string) => places.find((p) => p.key === k)?.name ?? k;
  const alt = result.alternative_origin;
  const worst = Math.max(0, ...result.plans.map((p) => p.disruption_delay_p50_h ?? 0));
  return (
    <Card data-testid="route-disruptions">
      <CardHeader
        title="Disruptions on this route"
        subtitle={`Plans wait while these stop cargo; up to +${fmt(worst, 0)} h at the median`}
        aside={<DataBadge mode={result.scenario ? "synthetic" : "live"} sources={["c2", "nexus"]} />}
      />
      <ul className="flex flex-col gap-2 text-sm">
        {events.map((e) => (
          <li key={`${e.label}-${e.place}`} className="flex items-start gap-2">
            <CloudLightning className="mt-0.5 size-4 shrink-0 text-warn" aria-hidden />
            <span>
              <span className="font-medium">{e.label}</span>{" "}
              <span className="text-muted">
                at {name(e.place)}: stops {e.modes.map((m) => MODE_WORDS[m] ?? m).join(", ")} from {dhakaTime(e.start)},{" "}
                {e.end ? `until ${dhakaTime(e.end)}` : `about ${fmt(e.p50_h, 0)} h (P50)`}; {Math.round(e.prob * 100)}% likely
              </span>
            </span>
          </li>
        ))}
      </ul>
      {alt ? (
        <div className="mt-3 flex flex-wrap items-center gap-3 border-t border-border pt-3 text-sm">
          <span className="text-muted">
            {name(result.origin)} is stopped. If the cargo can be landed at {name(alt)} instead (the ship&apos;s diversion is not modelled):
          </span>
          <button
            type="button"
            onClick={() => onReplan(alt)}
            disabled={pending}
            className="rounded-[var(--radius-control)] border border-primary px-3 py-1.5 text-sm font-medium text-primary disabled:opacity-60"
            data-testid="replan-alt"
          >
            Plan from {name(alt)}
          </button>
        </div>
      ) : null}
    </Card>
  );
}
