import { describe, expect, it } from "vitest";

import { nextSteps } from "./copy";
import { highlight } from "./highlight";
import { findLinks } from "./links";

describe("highlight", () => {
  it("marks quotes and keeps the message intact", () => {
    const parts = highlight("Sila masukkan TAC dalam 24 jam", ["dalam 24 jam", "masukkan TAC"]);
    expect(parts.filter((p) => p.marked).map((p) => p.text)).toEqual(["masukkan TAC", "dalam 24 jam"]);
    expect(parts.map((p) => p.text).join("")).toBe("Sila masukkan TAC dalam 24 jam");
  });

  it("merges overlapping quotes and ignores missing ones", () => {
    const parts = highlight("abcdef", ["bcd", "cde", "zzz"]);
    expect(parts).toEqual([
      { text: "a", marked: false },
      { text: "bcde", marked: true },
      { text: "f", marked: false },
    ]);
  });
});

describe("nextSteps", () => {
  it("always warns about codes when the risk is high", () => {
    expect(nextSteps("high", [], "en").map((s) => s.id)).toEqual(["secret", "verify"]);
  });

  it("only mentions a link when the message has one", () => {
    expect(nextSteps("high", ["credential_request"], "en").map((s) => s.id)).not.toContain("link");
    expect(nextSteps("high", ["suspicious_link"], "en").map((s) => s.id)).toContain("link");
  });

  it("lists each step once", () => {
    expect(nextSteps("medium", ["urgency", "impersonation"], "ms").map((s) => s.id)).toEqual(["verify"]);
  });
});

describe("findLinks", () => {
  it("finds links and drops trailing punctuation and repeats", () => {
    expect(findLinks("Klik https://a.top/x. Atau bit.ly/abc, https://a.top/x!")).toEqual(["https://a.top/x", "bit.ly/abc"]);
  });

  it("does not mistake prices, times or file names for links", () => {
    expect(findLinks("RM2.50 pukul 9.30 pagi. Kad_Kahwin.apk")).toEqual([]);
  });
});
