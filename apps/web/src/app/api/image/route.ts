import { askAi, fail, readBytes } from "@/lib/ai-service";
import { imageText, MAX_UPLOAD } from "@/lib/schema";

export const maxDuration = 75;

export async function POST(request: Request) {
  const data = await readBytes(request, MAX_UPLOAD);
  if (!data?.byteLength) return fail("UNREADABLE_IMAGE", 400);
  return askAi(request, imageText, {
    path: "/read-image",
    headers: { "Content-Type": "application/octet-stream" },
    body: data,
    on400: "UNREADABLE_IMAGE",
    on503: "IMAGE_OFF",
  });
}
