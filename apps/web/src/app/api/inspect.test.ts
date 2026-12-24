import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { POST as filePost } from "./file/route";
import { POST as imagePost } from "./image/route";
import { POST as linkPost } from "./link/route";

const good = {
  risk_score: 90,
  risk_level: "high",
  red_flags: [],
  looked_inside: true,
  screenshot: "aGk=",
  page_title: null,
  ai_used: false,
};
const meta = { filename: "kad jemputan 💌.apk", size: 3, sha256: "a".repeat(64), language: "ms" };

const request = (body: BodyInit, headers = {}) => new Request("http://app.test", { method: "POST", body, headers });

describe("inspection routes", () => {
  beforeEach(() => {
    vi.stubEnv("AI_SERVICE_URL", "http://ai.test");
    vi.stubEnv("AI_SERVICE_TOKEN", "secret");
    vi.spyOn(console, "error").mockImplementation(() => {});
  });
  afterEach(() => {
    vi.unstubAllEnvs();
    vi.unstubAllGlobals();
  });

  const answer = (body: unknown, status = 200) => {
    const mock = vi.fn<typeof fetch>(async () => Response.json(body, { status }));
    vi.stubGlobal("fetch", mock);
    return mock;
  };

  it("passes a file along untouched, with its name in a safe header", async () => {
    const mock = answer(good);
    const reply = await filePost(request("abc", { "x-file-meta": encodeURIComponent(JSON.stringify(meta)) }));
    expect(reply.status).toBe(200);
    const sent = mock.mock.calls[0][1];
    expect(new TextDecoder().decode(sent?.body as Uint8Array)).toBe("abc");
    const header = (sent?.headers as Record<string, string>)["X-File-Meta"];
    expect(JSON.parse(Buffer.from(header, "base64url").toString()).filename).toBe(meta.filename);
  });

  it("refuses a file without details, or one that is too big", async () => {
    answer(good);
    expect((await filePost(request("abc"))).status).toBe(400);
    const headers = { "x-file-meta": encodeURIComponent(JSON.stringify(meta)) };
    expect((await filePost(request(new Uint8Array(4_000_001), headers))).status).toBe(400);
  });

  it("never sends the visitor's address to the AI service", async () => {
    const mock = answer(good);
    await linkPost(request(JSON.stringify({ url: "https://a.com", language: "en" }), { "x-real-ip": "203.0.113.9" }));
    expect(JSON.stringify(mock.mock.calls[0])).not.toContain("203.0.113.9");
  });

  it.each([
    [400, "BAD_LINK"],
    [429, "RATE_LIMITED"],
    [500, "UNAVAILABLE"],
  ])("turns a %i for a link into %s", async (status, code) => {
    answer({}, status);
    const reply = await linkPost(request(JSON.stringify({ url: "https://a.com", language: "en" })));
    expect((await reply.json()).error.code).toBe(code);
  });

  it("says so when screenshots cannot be read", async () => {
    answer({}, 503);
    expect((await (await imagePost(request("x"))).json()).error.code).toBe("IMAGE_OFF");
  });

  it("refuses a picture that is not plain base64", async () => {
    answer({ ...good, screenshot: '"><script>' });
    expect((await linkPost(request(JSON.stringify({ url: "https://a.com", language: "en" })))).status).toBe(503);
  });
});
