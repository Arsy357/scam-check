import { createHmac } from "node:crypto";
import type { z } from "zod";

import type { ErrorCode } from "./schema";

/** Server only. The one place that knows the AI service's address and token. */

// A sleeping free host can take about a minute to wake.
const TIMEOUT_MS = 70_000;

export function fail(code: ErrorCode, status: number) {
  return Response.json({ error: { code } }, { status });
}

/** Identifies a visitor for rate limits without passing their address on. */
function clientKey(request: Request, secret: string) {
  const address = request.headers.get("x-real-ip") ?? request.headers.get("x-forwarded-for")?.split(",")[0] ?? "unknown";
  return createHmac("sha256", secret).update(address.trim()).digest("hex").slice(0, 32);
}

const KNOWN: Partial<Record<number, ErrorCode>> = { 422: "UNREADABLE_IMAGE", 429: "RATE_LIMITED" };

type Call = { path: string; body: BodyInit; headers?: Record<string, string>; on400?: ErrorCode; on503?: ErrorCode };

export async function askAi<T>(request: Request, schema: z.ZodType<T>, call: Call): Promise<Response> {
  const url = process.env.AI_SERVICE_URL;
  const token = process.env.AI_SERVICE_TOKEN;
  if (!url || !token) {
    console.error("AI_SERVICE_URL or AI_SERVICE_TOKEN is not set");
    return fail("UNAVAILABLE", 503);
  }
  try {
    const reply = await fetch(new URL(call.path, url), {
      method: "POST",
      headers: { ...call.headers, Authorization: `Bearer ${token}`, "X-Client-Key": clientKey(request, token) },
      body: call.body,
      signal: AbortSignal.timeout(TIMEOUT_MS),
      cache: "no-store",
    });
    if (reply.status === 400) return fail(call.on400 ?? "INVALID_INPUT", 400);
    if (reply.status === 503 && call.on503) return fail(call.on503, 503);
    const known = KNOWN[reply.status];
    if (known) return fail(known, reply.status);
    if (!reply.ok) throw new Error(`AI service returned ${reply.status}`);
    return Response.json(schema.parse(await reply.json()));
  } catch (error) {
    console.error(`${call.path} failed:`, error instanceof Error ? error.message : error);
    return fail("UNAVAILABLE", 503);
  }
}

/** Read a body, or null if it is over the limit. */
export async function readBytes(request: Request, max: number): Promise<Uint8Array<ArrayBuffer> | null> {
  const data = await request.arrayBuffer();
  return data.byteLength > max ? null : new Uint8Array(data);
}
