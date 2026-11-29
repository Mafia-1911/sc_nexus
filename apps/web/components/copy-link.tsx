"use client";

import { Check, Link2 } from "lucide-react";
import { useState } from "react";

/** Copies an absolute link to a path on this site (buyer tracking links, A-151). */
export function CopyLink({ path, label = "Copy buyer link" }: { path: string; label?: string }) {
  const [done, setDone] = useState(false);
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(new URL(path, window.location.origin).toString());
      setDone(true);
      setTimeout(() => setDone(false), 2000);
    } catch {
      window.open(path, "_blank", "noopener");
    }
  };
  return (
    <button type="button" onClick={copy} className="inline-flex items-center gap-1 rounded-[var(--radius-control)] border border-border px-2 py-1 text-xs text-primary" data-testid="copy-track-link">
      {done ? <Check className="size-3.5" aria-hidden /> : <Link2 className="size-3.5" aria-hidden />}
      {done ? "Copied" : label}
    </button>
  );
}
