"use server";

import { api } from "@/lib/api/server";
import type { components } from "@/lib/api/types";

export type EstimateIn = components["schemas"]["ShipmentEstimateIn"];
export type EstimateOut = components["schemas"]["ShipmentEstimateOut"];
export type EstimateMeta = components["schemas"]["Meta"];

/** Door estimate for a shipment the user describes (A-159); the browser never calls the API. */
export async function estimateShipment(body: EstimateIn): Promise<{ data?: EstimateOut; meta?: EstimateMeta; error?: string }> {
  const client = await api();
  const { data, error, response } = await client.POST("/api/v1/shipments/estimate", { body });
  if (data) return { data: data.data, meta: data.meta };
  const detail = (error as { detail?: unknown } | undefined)?.detail;
  return { error: typeof detail === "string" ? detail : `estimate failed (${response.status})` };
}
