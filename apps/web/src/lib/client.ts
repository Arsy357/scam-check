import type { z } from "zod";

import { checkResult, imageText, inspectResult, MAX_UPLOAD, type ErrorCode, type Language } from "./schema";

/** Browser side calls to our own API. */

export class CheckError extends Error {
  constructor(readonly code: ErrorCode) {
    super(code);
  }
}

async function post<T>(path: string, schema: z.ZodType<T>, body: BodyInit, headers?: Record<string, string>): Promise<T> {
  let reply: Response;
  try {
    reply = await fetch(path, { method: "POST", body, headers });
  } catch {
    throw new CheckError("UNAVAILABLE");
  }
  const data = await reply.json().catch(() => null);
  if (!reply.ok) throw new CheckError(data?.error?.code ?? "UNAVAILABLE");
  const parsed = schema.safeParse(data);
  if (!parsed.success) throw new CheckError("UNAVAILABLE");
  return parsed.data;
}

const JSON_TYPE = { "Content-Type": "application/json" };

export const checkMessage = (text: string, language: Language) =>
  post("/api/check", checkResult, JSON.stringify({ text, language }), JSON_TYPE);

export const inspectLink = (url: string, language: Language) =>
  post("/api/link", inspectResult, JSON.stringify({ url, language }), JSON_TYPE);

export async function inspectFile(file: File, language: Language) {
  // Hashing happens on the phone, so even a file too big to send gets a fingerprint check.
  const bytes = await file.arrayBuffer();
  const digest = new Uint8Array(await crypto.subtle.digest("SHA-256", bytes));
  const sha256 = Array.from(digest, (b) => b.toString(16).padStart(2, "0")).join("");
  const meta = { filename: file.name.slice(-255) || "file", size: file.size, sha256, language };
  return post("/api/file", inspectResult, file.size <= MAX_UPLOAD ? bytes : new ArrayBuffer(0), {
    "X-File-Meta": encodeURIComponent(JSON.stringify(meta)),
  });
}

/** Shrink a screenshot so it uploads quickly, then ask for its text. */
export async function readScreenshot(file: File): Promise<string> {
  const image = await createImageBitmap(file).catch(() => null);
  if (!image) throw new CheckError("UNREADABLE_IMAGE");
  const scale = Math.min(1, 1600 / Math.max(image.width, image.height));
  const canvas = document.createElement("canvas");
  canvas.width = Math.round(image.width * scale);
  canvas.height = Math.round(image.height * scale);
  canvas.getContext("2d")?.drawImage(image, 0, 0, canvas.width, canvas.height);
  const blob = await new Promise<Blob | null>((done) => canvas.toBlob(done, "image/jpeg", 0.85));
  if (!blob) throw new CheckError("UNREADABLE_IMAGE");
  return (await post("/api/image", imageText, blob)).text;
}
