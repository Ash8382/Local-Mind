import { describe, expect, it } from "vitest";
import { linkifyCitations } from "./citations";

describe("linkifyCitations", () => {
  it("turns a single citation into a source link", () => {
    expect(linkifyCitations("JWT를 씁니다 [1].")).toBe(
      "JWT를 씁니다 [1](#source-1)."
    );
  });

  it("expands multi-citation markers", () => {
    expect(linkifyCitations("근거 [1, 3]")).toBe(
      "근거 [1](#source-1), [3](#source-3)"
    );
  });

  it("leaves fenced code blocks untouched", () => {
    const md = "text [1]\n```\narr[1] = 2\n```\nafter [2]";
    expect(linkifyCitations(md)).toBe(
      "text [1](#source-1)\n```\narr[1] = 2\n```\nafter [2](#source-2)"
    );
  });

  it("handles an unclosed fence at the end", () => {
    const md = "ok [1]\n```\nstill code [2]";
    expect(linkifyCitations(md)).toBe(
      "ok [1](#source-1)\n```\nstill code [2]"
    );
  });

  it("ignores non-numeric brackets", () => {
    expect(linkifyCitations("see [abc] and [1x]")).toBe(
      "see [abc] and [1x]"
    );
  });
});
