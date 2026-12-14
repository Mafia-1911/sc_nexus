"use client";

import { useEffect } from "react";

/** Starts the API waking while someone reads the landing page or types a password: Render's
 *  free plan sleeps after 15 idle minutes and takes up to ~80 s to wake (feedback 2026-12-15).
 *  Once per browser session; the answer is ignored. */
export function WakeApi() {
  useEffect(() => {
    try {
      if (sessionStorage.getItem("api-woken")) return;
      sessionStorage.setItem("api-woken", "1");
    } catch {
      /* storage off: wake anyway */
    }
    void fetch("/healthz", { cache: "no-store", keepalive: true }).catch(() => undefined);
  }, []);
  return null;
}
