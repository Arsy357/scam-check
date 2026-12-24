import { askAi, fail } from "@/lib/ai-service";
import { inspectResult, linkRequest } from "@/lib/schema";

export const maxDuration = 75;

export async function POST(request: Request) {
  const input = linkRequest.safeParse(await request.json().catch(() => null));
  if (!input.success) return fail("BAD_LINK", 400);
  return askAi(request, inspectResult, {
    path: "/inspect-link",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      request_id: crypto.randomUUID(),
      url: input.data.url,
      response_language: input.data.language,
    }),
    on400: "BAD_LINK",
  });
}
