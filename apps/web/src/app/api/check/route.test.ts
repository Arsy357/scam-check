import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { POST } from "./route";

const good = {
  request_id: "r",
  risk_score: 90,
  risk_level: "high",
  red_flags: [],
  meta: { ai_used: true, provider: "gemini", model: "m" },
};

function post(body: unknown) {
  return POST(new Request("http://app.test/api/check", { method: "POST", body: JSON.stringify(body) }));
}

describe("POST /api/check", () => {
  beforeEach(() => {
    vi.stubEnv("AI_SERVICE_URL", "http://ai.test");
    vi.stubEnv("AI_SERVICE_TOKEN", "secret");
    vi.spyOn(console, "error").mockImplementation(() => {});
  });
  afterEach(() => {
    vi.unstubAllEnvs();
    vi.unstubAllGlobals();
  });

  it("sends the token to the AI service and returns only what the page needs", async () => {
    const fetchMock = vi.fn<typeof fetch>(async () => Response.json(good));
    vi.stubGlobal("fetch", fetchMock);
    const reply = await post({ text: "hello", language: "en" });
    expect(reply.status).toBe(200);
    expect(await reply.json()).toEqual({ risk_score: 90, risk_level: "high", red_flags: [], meta: { ai_used: true } });
    expect(fetchMock.mock.calls[0][1]?.headers).toMatchObject({ Authorization: "Bearer secret" });
  });

  it.each([{ text: "  ", language: "en" }, { text: "a".repeat(4001), language: "en" }, { text: "hi", language: "fr" }, null])(
    "rejects invalid input",
    async (body) => {
      expect((await post(body)).status).toBe(400);
    },
  );

  it.each([
    ["an error", async () => new Response("", { status: 500 })],
    ["the wrong shape", async () => Response.json({ hello: 1 })],
    ["nothing", async () => Promise.reject(new Error("down"))],
  ])("returns 503 when the AI service gives %s", async (_name, handler) => {
    vi.stubGlobal("fetch", handler);
    expect((await post({ text: "hi", language: "en" })).status).toBe(503);
  });
});
