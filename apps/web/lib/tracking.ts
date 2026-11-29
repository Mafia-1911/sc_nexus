import "server-only";

import { SignJWT, jwtVerify } from "jose";

/** Buyer tracking links (A-151): a signed, read-only pointer to one shipment in one scenario,
 *  valid 30 days; no account is needed to open one. Signed with AUTH_SECRET. Without it accounts
 *  are off and every page is open anyway (local stack, e2e), so a fixed local key adds no
 *  exposure. */
export type TrackClaim = { sid: string; sc: string };

const DAYS = 30;

function key(): Uint8Array | null {
  const secret = process.env.AUTH_SECRET || "cportal-local-tracking-only";
  return new TextEncoder().encode(`track:${secret}`);
}

export function trackingEnabled(): boolean {
  return key() !== null;
}

export async function signTrack(claim: TrackClaim): Promise<string | null> {
  const k = key();
  if (!k) return null;
  return new SignJWT({ sc: claim.sc })
    .setProtectedHeader({ alg: "HS256" })
    .setSubject(claim.sid)
    .setIssuedAt()
    .setExpirationTime(`${DAYS}d`)
    .sign(k);
}

export async function readTrack(token: string): Promise<TrackClaim | null> {
  const k = key();
  if (!k) return null;
  try {
    const { payload } = await jwtVerify(token, k, { algorithms: ["HS256"] });
    if (typeof payload.sub !== "string" || typeof payload.sc !== "string") return null;
    return { sid: payload.sub, sc: payload.sc };
  } catch {
    return null;
  }
}
