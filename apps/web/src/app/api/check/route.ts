import { askAi, fail } from "@/lib/ai-service";
import { checkRequest, checkResult } from "@/lib/schema";

export const maxDuration = 75;

export async function POST(request: Request) {
  const input = checkRequest.safeParse(await request.json().catch(() => null));
  if (!input.success) return fail("INVALID_INPUT", 400);
  return askAi(request, checkResult, {
    path: "/analyze",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      request_id: crypto.randomUUID(),
      input: { type: "text", text: input.data.text },
      response_language: input.data.language,
    }),
  });
}
