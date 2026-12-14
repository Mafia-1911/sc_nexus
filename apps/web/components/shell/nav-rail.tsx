"use client";

import { Anchor, Database, FlaskConical, Landmark, LayoutDashboard, Network, Radar, Route, ScanSearch, Ship } from "lucide-react";
import Link, { useLinkStatus } from "next/link";
import { usePathname } from "next/navigation";

import { cn } from "@/lib/utils";

export const PAGES = [
  { href: "/", label: "Control Tower", Icon: LayoutDashboard },
  { href: "/ports", label: "Ports & Vessels", Icon: Anchor },
  { href: "/network", label: "Supplier Network", Icon: Network },
  { href: "/radar", label: "Disruption Radar", Icon: Radar },
  { href: "/tariffs", label: "Tariff Monitor", Icon: Landmark },
  { href: "/routes", label: "Route Planner", Icon: Route },
  { href: "/shipments", label: "Shipments", Icon: Ship },
  { href: "/quality", label: "Quality Lab", Icon: ScanSearch },
  { href: "/scenarios", label: "Scenario Studio", Icon: FlaskConical },
  { href: "/data", label: "Data & Models", Icon: Database },
] as const;

/** The page icon, swapped for a spinner while its page loads (feedback 2026-12-15). */
function NavIcon({ Icon }: { Icon: (typeof PAGES)[number]["Icon"] }) {
  const { pending } = useLinkStatus();
  return pending ? (
    <span className="spinner size-4 shrink-0" role="status" aria-label="Loading" data-testid="nav-pending" />
  ) : (
    <Icon aria-hidden className="size-4 shrink-0" />
  );
}

/** Left rail with icons and labels (05 §3). */
export function NavRail() {
  const path = usePathname();
  return (
    <nav aria-label="Main" className="flex flex-col gap-1">
      {PAGES.map(({ href, label, Icon }) => {
        const active = href === "/" ? path === "/" : path.startsWith(href);
        return (
          <Link
            key={href}
            href={href}
            aria-current={active ? "page" : undefined}
            className={cn(
              "flex items-center gap-3 rounded-[var(--radius-control)] px-3 py-2 text-sm",
              active ? "bg-primary text-on-primary" : "text-muted hover:bg-surface-2 hover:text-text",
            )}
          >
            <NavIcon Icon={Icon} />
            <span className="hidden lg:inline">{label}</span>
          </Link>
        );
      })}
    </nav>
  );
}
