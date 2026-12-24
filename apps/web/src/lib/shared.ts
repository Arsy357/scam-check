/** What another app shared with us. public/sw.js puts it here. */
const CACHE = "shared";

export async function takeShared(): Promise<{ text: string; file: File | null } | null> {
  if (!("caches" in window) || !new URLSearchParams(location.search).has("shared")) return null;
  history.replaceState(null, "", "/");
  const cache = await caches.open(CACHE);
  const [text, file] = await Promise.all([cache.match("/shared/text"), cache.match("/shared/file")]);
  await caches.delete(CACHE);
  if (!text && !file) return null;
  const blob = await file?.blob();
  const name = decodeURIComponent(file?.headers.get("x-name") ?? "file");
  return { text: (await text?.text()) ?? "", file: blob ? new File([blob], name, { type: blob.type }) : null };
}
