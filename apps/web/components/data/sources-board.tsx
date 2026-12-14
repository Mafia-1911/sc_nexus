"use client";

import { useState } from "react";

import { Badge } from "@/components/ui/badge";
import type { components } from "@/lib/api/types";
import { SOURCE_TAKES } from "@/lib/source-takes";
import { dhakaTime, fmt } from "@/lib/utils";

type Source = components["schemas"]["SourceOut"];

const STATUS_TONE: Record<string, "ok" | "info" | "warn" | "danger" | "neutral"> = {
  verified: "ok",
  manual: "info",
  "needs-registration": "warn",
  blocked: "danger",
};

/** The filters asked for (feedback 2026-12-15), in the registry's own status words. */
const FILTERS: { key: string; label: string }[] = [
  { key: "all", label: "All" },
  { key: "verified", label: "Verified" },
  { key: "needs-registration", label: "Needs user registration" },
  { key: "manual", label: "Manually added" },
  { key: "blocked", label: "Blocked" },
];

export function SourcesBoard({ rows }: { rows: Source[] }) {
  const [filter, setFilter] = useState("all");
  const count = (k: string) => (k === "all" ? rows.length : rows.filter((s) => s.status === k).length);
  const shown = filter === "all" ? rows : rows.filter((s) => s.status === filter);
  return (
    <div>
      <div className="mb-3 flex flex-wrap gap-1.5" role="group" aria-label="Filter sources by status" data-testid="source-filters">
        {FILTERS.filter((f) => count(f.key)).map((f) => (
          <button
            key={f.key}
            type="button"
            aria-pressed={filter === f.key}
            onClick={() => setFilter(f.key)}
            className={`rounded-full border px-2.5 py-0.5 text-xs ${filter === f.key ? "border-primary bg-primary text-on-primary" : "border-border text-muted hover:text-text"}`}
          >
            {f.label} <span className="tabular">{count(f.key)}</span>
          </button>
        ))}
      </div>
      <div className="overflow-x-auto" tabIndex={0} role="region" aria-label="Data sources">
        <table className="w-full min-w-[900px] table-fixed text-sm" data-testid="sources">
          <colgroup>
            <col className="w-[17%]" />
            <col className="w-[11%]" />
            <col className="w-[9%]" />
            <col className="w-[12%]" />
            <col className="w-[15%]" />
            <col className="w-[36%]" />
          </colgroup>
          <thead className="text-left text-xs text-muted">
            <tr>
              <th className="py-2 pr-3 font-medium">Source</th>
              <th className="py-2 pr-3 font-medium">Status</th>
              <th className="py-2 pr-3 font-medium">Mode</th>
              <th className="py-2 pr-3 font-medium">Last success · rows</th>
              <th className="py-2 pr-3 font-medium">Licence</th>
              <th className="py-2 pr-3 font-medium">What we take</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {shown.map((s) => {
              const mode = s.effective_mode ?? s.default_mode ?? "off";
              const degraded = s.failures >= 2;
              return (
                <tr key={s.ds_id} data-source={s.ds_id} className="align-top">
                  <td className="py-2 pr-3">
                    <div className="font-mono text-xs text-muted">
                      {s.ds_id} · {s.tier}
                    </div>
                    <div className="truncate" title={s.name}>
                      {s.name}
                    </div>
                  </td>
                  <td className="py-2 pr-3">
                    <Badge tone={STATUS_TONE[s.status] ?? "neutral"}>{s.status}</Badge>
                  </td>
                  <td className="py-2 pr-3 text-xs">
                    <span className={degraded ? "text-warn" : undefined}>
                      {mode}
                      {degraded ? ` (fallback after ${s.failures} failures)` : ""}
                    </span>
                    {s.cadence ? <div className="text-muted">{s.cadence}</div> : null}
                  </td>
                  <td className="tabular py-2 pr-3 text-xs">
                    {s.last_success_ts ? dhakaTime(s.last_success_ts) : "—"}
                    {s.freshness_h !== null && s.freshness_h !== undefined ? <div className="text-muted">{fmt(s.freshness_h, 1)} h ago</div> : null}
                    {s.records_last_run ? <div className="text-muted">{fmt(s.records_last_run)} rows</div> : null}
                  </td>
                  <td className="py-2 pr-3 text-xs">
                    <div className="flex items-start gap-2">
                      {s.nc ? (
                        <Badge tone="warn" title="Non-commercial licence (Q-06)">
                          NC
                        </Badge>
                      ) : null}
                      <span className="line-clamp-3 text-muted" title={s.licence ?? undefined}>
                        {s.licence ?? "—"}
                      </span>
                    </div>
                  </td>
                  <td className="py-2 pr-3 text-xs" data-testid="source-takes">
                    <p>{SOURCE_TAKES[s.ds_id] ?? "—"}</p>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
