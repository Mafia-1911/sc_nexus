"use client";

import { ChevronDown, ChevronUp } from "lucide-react";

/** "Show all N" / "Show fewer" under a long list (feedback 2026-12-15): lists start short and
 *  open to the whole list in place. Renders nothing when everything already fits. */
export function ExpandToggle({
  expanded,
  total,
  shown,
  onToggle,
  noun = "rows",
  testId,
}: {
  expanded: boolean;
  total: number;
  shown: number;
  onToggle: () => void;
  noun?: string;
  testId?: string;
}) {
  if (total <= shown) return null;
  return (
    <button
      type="button"
      aria-expanded={expanded}
      onClick={onToggle}
      data-testid={testId}
      className="mt-2 inline-flex items-center gap-1 rounded-full border border-border px-3 py-1 text-xs text-muted hover:border-primary hover:text-text"
    >
      {expanded ? (
        <>
          <ChevronUp className="size-3.5" aria-hidden /> Show fewer
        </>
      ) : (
        <>
          <ChevronDown className="size-3.5" aria-hidden /> Show all {total} {noun}
        </>
      )}
    </button>
  );
}
