import { askAi, fail, readBytes } from "@/lib/ai-service";
import { fileMeta, inspectResult, MAX_UPLOAD } from "@/lib/schema";

export const maxDuration = 75;

/** The body is the file, passed along untouched. We never open, unpack or save it here. */
export async function POST(request: Request) {
  let details: unknown = null;
  try {
    details = JSON.parse(decodeURIComponent(request.headers.get("x-file-meta") ?? ""));
  } catch {}
  const meta = fileMeta.safeParse(details);
  const data = await readBytes(request, MAX_UPLOAD);
  if (!meta.success || !data) return fail("INVALID_INPUT", 400);

  const { filename, size, sha256, language } = meta.data;
  const header = { request_id: crypto.randomUUID(), filename, size, sha256, response_language: language };
  return askAi(request, inspectResult, {
    path: "/inspect-file",
    headers: {
      "Content-Type": "application/octet-stream",
      "X-File-Meta": Buffer.from(JSON.stringify(header)).toString("base64url"),
    },
    body: data,
  });
}
