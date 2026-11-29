import type { Line } from "@/lib/c5";
import { fmt } from "@/lib/utils";

type Backtest = {
  lines?: number;
  mean_lots?: number;
  mae?: number;
  mae_base_rate?: number;
  coverage_80?: number;
};

/** F-6: how many of the line's next 10 lots fail AQL (beta-binomial Monte Carlo), as a
 *  distribution with its 80 % band, plus the backtest against the base rate. */
export function NextLots({ line, backtest, testDays }: { line: Line; backtest?: Backtest; testDays?: number }) {
  const f = line.next10;
  if (!f) return null;
  const w = 520;
  const h = 110;
  const pad = { l: 8, r: 8, t: 8, b: 20 };
  const top = Math.max(...f.distribution, 0.01);
  const step = (w - pad.l - pad.r) / f.distribution.length;
  const [lo, hi] = f.band_80;
  const held = backtest?.coverage_80;
  const fit = held == null ? "" : held > 0.9 ? " (wider than it needs to be)" : held < 0.7 ? " (too narrow)" : "";
  return (
    <div className="mt-3 border-t border-border pt-3" data-testid="next-lots">
      <p className="text-sm">
        <span className="font-medium">Next {f.lots} lots:</span>{" "}
        <span className="tabular font-semibold">{fmt(f.expected_failures, 1)}</span> expected to fail AQL{" "}
        <span className="text-muted">
          (80 %: {lo === hi ? lo : `${lo}–${hi}`}) · at least one fails {fmt(f.p_any * 100)} % · plan: sample {f.sample_size}, accept ≤ {f.accept}
        </span>
      </p>
      <svg viewBox={`0 0 ${w} ${h}`} className="mt-2 w-full rounded-[var(--radius-control)] bg-[var(--chart-surface)]" role="img" aria-label={`Chance of 0 to ${f.lots} failing lots among the next ${f.lots}; 80 % band ${lo} to ${hi}`}>
        {f.distribution.map((p, k) => {
          const bh = (p / top) * (h - pad.t - pad.b);
          const inBand = k >= lo && k <= hi;
          return (
            <g key={k}>
              <rect x={pad.l + k * step + 3} y={h - pad.b - bh} width={step - 6} height={bh} rx={2} fill="var(--primary)" fillOpacity={inBand ? 0.85 : 0.3}>
                <title>{`${k} failing: ${fmt(p * 100, 1)} %`}</title>
              </rect>
              <text x={pad.l + k * step + step / 2} y={h - 6} textAnchor="middle" className="fill-[var(--text-muted)] text-[10px]">
                {k}
              </text>
            </g>
          );
        })}
      </svg>
      <p className="mt-1 text-xs text-muted">
        Failing lots out of the next {f.lots}; dark bars are the 80 % band. Line mean drawn from its posterior, each lot&apos;s rate around it.
        {backtest?.lines ? (
          <>
            {" "}
            Backtest, last {testDays ?? 20} days ({backtest.lines} lines, ≈ {fmt(backtest.mean_lots ?? 0, 0)} lots each): off by {fmt(backtest.mae ?? 0, 2)} lots on average vs {fmt(backtest.mae_base_rate ?? 0, 2)} for the base rate; the 80 % band held {fmt((held ?? 0) * 100)} %{fit}.
          </>
        ) : null}
      </p>
    </div>
  );
}
