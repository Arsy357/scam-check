// Receives what you share from WhatsApp or SMS. It stays on the phone until the
// page reads it, so shared messages never appear in a web address or server log.
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (event) => event.waitUntil(self.clients.claim()));

self.addEventListener("fetch", (event) => {
  const url = new URL(event.request.url);
  if (event.request.method === "POST" && url.origin === location.origin && url.pathname === "/share") {
    event.respondWith(receive(event.request));
  }
});

async function receive(request) {
  const form = await request.formData();
  await caches.delete("shared");
  const cache = await caches.open("shared");
  const text = ["title", "text", "url"].map((key) => form.get(key)).filter(Boolean).join("\n");
  if (text) await cache.put("/shared/text", new Response(text));
  const file = form.get("file");
  if (file && file.size) {
    const headers = { "x-name": encodeURIComponent(file.name), "content-type": file.type || "application/octet-stream" };
    await cache.put("/shared/file", new Response(file, { headers }));
  }
  return Response.redirect("/?shared=1", 303);
}
