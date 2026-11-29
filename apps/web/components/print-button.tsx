"use client";

import { Printer } from "lucide-react";

/** Opens the browser's print dialog ("Save as PDF" makes the file); hidden on paper. */
export function PrintButton({ label = "Print or save as PDF" }: { label?: string }) {
  return (
    <button
      type="button"
      onClick={() => window.print()}
      className="inline-flex items-center gap-1.5 rounded-[var(--radius-control)] border border-border px-3 py-1.5 text-sm hover:bg-surface-2 print:hidden"
      data-testid="print"
    >
      <Printer className="size-4" aria-hidden />
      {label}
    </button>
  );
}
