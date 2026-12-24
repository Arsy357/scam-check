import { checkRequest, checkResult, type ErrorCode } from "@/lib/schema";

// A sleeping free host can take about a minute to wake.
export const maxDuration = 75;
const TIMEOUT_MS = 70_000;

function fail(code: ErrorCode, status: number) {
  return Response.json({ error: { code } }, { status });
}

/** The browser calls this route. Only this route knows the AI service's address and token. */
export async function POST(request: Request) {
  const input = checkRequest.safeParse(await request.json().catch(() => null));
  if (!input.success) return fail("INVALID_INPUT", 400);

  const url = process.env.AI_SERVICE_URL;
  const token = process.env.AI_SERVICE_TOKEN;
  const requestId = crypto.randomUUID();
  if (!url || !token) {
    console.error("AI_SERVICE_URL or AI_SERVICE_TOKEN is not set");
    return fail("UNAVAILABLE", 503);
  }

  try {
    const reply = await fetch(new URL("/analyze", url), {
      method: "POST",
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
      body: JSON.stringify({
        request_id: requestId,
        input: { type: "text", text: input.data.text },
        response_language: input.data.language,
      }),
      signal: AbortSignal.timeout(TIMEOUT_MS),
      cache: "no-store",
    });
    if (!reply.ok) throw new Error(`AI service returned ${reply.status}`);
    return Response.json(checkResult.parse(await reply.json()));
  } catch (error) {
    console.error(`check ${requestId} failed:`, error instanceof Error ? error.message : error);
    return fail("UNAVAILABLE", 503);
  }
}
