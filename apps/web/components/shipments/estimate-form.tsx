"use client";

import { Calculator } from "lucide-react";
import { useState, useTransition } from "react";

import { type EstimateMeta, type EstimateOut, estimateShipment } from "@/app/(app)/shipments/actions";
import { DataBadge } from "@/components/data-badge";
import { Card, CardFooter, CardHeader } from "@/components/ui/card";
import { dhakaTime, fmt } from "@/lib/utils";

export type ShipOption = { id: string; name: string; status: string; berth_p50: string | null; berth_p90: string | null };
export type PlaceOption = { key: string; name: string };

const STATUS: Record<string, string> = { expected: "expected", at_anchorage: "at anchorage", in_port: "in port", at_berth: "at berth" };
const OTHER = "__other";
const field = "h-9 w-full rounded-[var(--radius-control)] border border-border-strong bg-surface px-2 text-sm text-text";

function hours(h: number): string {
  return Math.abs(h) >= 48 ? `${fmt(h / 24, 1)} d` : `${fmt(h)} h`;
}

/** A shipment the user describes → berth, release and door estimates (feedback 2026-12-15:
 *  real data has no order book, so the page gave nothing to do). Nothing is stored. */
export function EstimateForm({ ships, places }: { ships: ShipOption[]; places: PlaceOption[] }) {
  const [shipId, setShipId] = useState(ships[0]?.id ?? OTHER);
  const [shipName, setShipName] = useState("");
  const [eta, setEta] = useState("");
  const [dest, setDest] = useState(places.find((p) => p.key === "gazipur")?.key ?? places[0]?.key ?? "");
  const [teu, setTeu] = useState(1);
  const [reefer, setReefer] = useState(false);
  const [due, setDue] = useState("");
  const [out, setOut] = useState<{ data?: EstimateOut; meta?: EstimateMeta; error?: string } | null>(null);
  const [pending, start] = useTransition();
  const ship = ships.find((s) => s.id === shipId);

  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    start(async () => {
      setOut(
        await estimateShipment({
          dest,
          qty_teu: teu,
          reefer,
          due: due || null,
          ship: ship ? ship.name : shipName || null,
          berth_p50: ship?.berth_p50 ?? null,
          berth_p90: ship?.berth_p90 ?? null,
          eta: ship ? null : eta ? new Date(`${eta}:00+06:00`).toISOString() : null,
        }),
      );
    });
  };

  const r = out?.data;
  return (
    <Card data-testid="estimate">
      <CardHeader
        title="Estimate a shipment"
        subtitle="Which ship carries your containers and where they go: when they berth, leave the port and reach your door. Uses today's Chattogram ships; nothing is saved."
      />
      <form onSubmit={submit} className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-6" aria-label="Shipment">
        <label className="flex flex-col gap-1 text-xs text-muted xl:col-span-2">
          Ship
          <select className={field} value={shipId} onChange={(e) => setShipId(e.target.value)} data-testid="estimate-ship">
            {ships.map((s) => (
              <option key={s.id} value={s.id}>
                {s.name} · {STATUS[s.status] ?? s.status}
                {s.berth_p50 ? ` · ${s.status === "at_berth" ? "berthed" : "berths"} ${dhakaTime(s.berth_p50)}` : ""}
              </option>
            ))}
            <option value={OTHER}>Not listed: enter its ETA</option>
          </select>
        </label>
        {ship ? null : (
          <>
            <label className="flex flex-col gap-1 text-xs text-muted">
              Ship name (optional)
              <input className={field} value={shipName} maxLength={80} onChange={(e) => setShipName(e.target.value)} placeholder="e.g. KOTA LAYANG" />
            </label>
            <label className="flex flex-col gap-1 text-xs text-muted">
              ETA at Chattogram (Dhaka time)
              <input className={field} type="datetime-local" required value={eta} onChange={(e) => setEta(e.target.value)} data-testid="estimate-eta" />
            </label>
          </>
        )}
        <label className="flex flex-col gap-1 text-xs text-muted">
          Deliver to
          <select className={field} value={dest} onChange={(e) => setDest(e.target.value)} data-testid="estimate-dest">
            {places.map((p) => (
              <option key={p.key} value={p.key}>
                {p.name}
              </option>
            ))}
          </select>
        </label>
        <label className="flex flex-col gap-1 text-xs text-muted">
          Containers (TEU)
          <input className={field} type="number" min={1} max={200} value={teu} onChange={(e) => setTeu(Math.max(1, Math.min(200, Number(e.target.value) || 1)))} />
        </label>
        <label className="flex flex-col gap-1 text-xs text-muted">
          Needed by (optional)
          <input className={field} type="date" value={due} onChange={(e) => setDue(e.target.value)} data-testid="estimate-due" />
        </label>
        <div className="flex items-end gap-3 sm:col-span-2 xl:col-span-6">
          <label className="flex items-center gap-2 text-xs">
            <input type="checkbox" checked={reefer} onChange={(e) => setReefer(e.target.checked)} /> Reefer (2–8 °C, pharma)
          </label>
          <button
            type="submit"
            disabled={pending || !dest}
            className="ml-auto inline-flex h-9 items-center gap-2 rounded-[var(--radius-control)] bg-primary px-4 text-sm font-medium text-on-primary disabled:opacity-60"
            data-testid="estimate-submit"
          >
            {pending ? <span className="spinner" aria-hidden /> : <Calculator className="size-4" aria-hidden />}
            {pending ? "Estimating…" : "Estimate"}
          </button>
        </div>
      </form>

      {out?.error ? (
        <p className="mt-3 text-sm text-danger" role="alert">
          {out.error}
        </p>
      ) : null}
      {r ? (
        <div className="mt-4 flex flex-col gap-3 border-t border-border pt-4" data-testid="estimate-result" aria-live="polite">
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
            <div className="rounded-[var(--radius-card)] border border-border bg-surface-2 p-3">
              <p className="text-xs text-muted">At your door (P50)</p>
              <p className="tabular text-xl font-semibold" data-testid="estimate-door">
                {dhakaTime(r.door_p50)}
              </p>
              <p className="text-[11px] text-muted">
                80 %: {dhakaTime(r.door_p10)} – {dhakaTime(r.door_p90)}
              </p>
            </div>
            <div className="rounded-[var(--radius-card)] border border-border bg-surface-2 p-3">
              <p className="text-xs text-muted">On time</p>
              <p className={`tabular text-xl font-semibold ${r.on_time_prob == null ? "" : r.on_time_prob >= 0.8 ? "text-ok" : r.on_time_prob >= 0.5 ? "text-warn" : "text-danger"}`}>
                {r.on_time_prob == null ? "—" : `${fmt(r.on_time_prob * 100)} %`}
              </p>
              <p className="text-[11px] text-muted">{r.due ? `by the end of ${r.due}` : "add a date to see it"}</p>
            </div>
            <div className="rounded-[var(--radius-card)] border border-border bg-surface-2 p-3">
              <p className="text-xs text-muted">Berths · leaves the port (P50)</p>
              <p className="tabular text-sm font-semibold">{dhakaTime(r.berth_p50)}</p>
              <p className="tabular text-sm">{dhakaTime(r.release_p50)}</p>
            </div>
            <div className="rounded-[var(--radius-card)] border border-border bg-surface-2 p-3">
              <p className="text-xs text-muted">Inland: {String(r.inland.plan ?? "")}</p>
              <p className="tabular text-sm font-semibold">
                {fmt(Number(r.inland.km))} km · {hours(Number(r.inland.time_p50_h))} (P90 {hours(Number(r.inland.time_p90_h))})
              </p>
              <p className="tabular text-[11px] text-muted">
                ≈ US$ {fmt(Number(r.inland.cost_usd))} · {fmt(Number(r.inland.co2e_kg))} kg CO2e
              </p>
            </div>
          </div>
          {r.drivers.length ? (
            <div>
              <p className="mb-1 text-xs font-medium">What moves the date (mean hours vs plan)</p>
              <ul className="flex flex-wrap gap-1.5 text-xs">
                {r.drivers.map((d) => (
                  <li key={String(d.label)} className="rounded-full border border-border px-2 py-0.5">
                    {String(d.label)} <span className="tabular text-muted">{Number(d.hours) > 0 ? "+" : ""}{fmt(Number(d.hours))} h</span>
                  </li>
                ))}
              </ul>
            </div>
          ) : null}
          <ul className="list-disc pl-5 text-xs text-muted">
            <li>Berth basis: {r.basis}.</li>
            {r.notes.map((n) => (
              <li key={n}>{n}</li>
            ))}
          </ul>
          {out?.meta ? (
            <CardFooter>
              <DataBadge mode={out.meta.mode} sources={out.meta.sources} asOf={out.meta.as_of} modes={out.meta.modes} />
              <span>{r.samples} Monte Carlo runs · estimate, not a carrier promise</span>
            </CardFooter>
          ) : null}
        </div>
      ) : null}
    </Card>
  );
}
