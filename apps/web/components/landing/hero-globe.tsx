"use client";

import dynamic from "next/dynamic";

/** three.js and the land dots load only here, after the page (their own chunk, no SSR). */
const Globe = dynamic(() => import("./globe"), { ssr: false, loading: () => null });

export function HeroGlobe() {
  return (
    <figure className="relative mx-auto w-full max-w-[560px]">
      <div className="relative aspect-square w-full" data-testid="landing-globe">
        {/* Soft glow behind the globe: the visual while three.js loads, or without WebGL */}
        <div
          aria-hidden
          className="absolute inset-[9%] rounded-full bg-[radial-gradient(circle_at_42%_38%,color-mix(in_srgb,var(--primary)_16%,transparent),transparent_68%)]"
        />
        <Globe />
      </div>
      <figcaption className="-mt-2 text-center text-xs text-muted">
        Container lanes into Chattogram and the road and rail corridor to Dhaka (illustration).
      </figcaption>
    </figure>
  );
}
