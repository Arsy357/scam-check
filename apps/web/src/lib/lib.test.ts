import { describe, expect, it } from "vitest";

import { nextSteps } from "./copy";
import { highlight } from "./highlight";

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
  it("always warns about links and codes when the risk is high", () => {
    expect(nextSteps("high", [], "en").map((s) => s.id)).toEqual(["link", "secret"]);
  });

  it("lists each step once", () => {
    expect(nextSteps("medium", ["urgency", "impersonation"], "ms").map((s) => s.id)).toEqual(["verify"]);
  });
});
