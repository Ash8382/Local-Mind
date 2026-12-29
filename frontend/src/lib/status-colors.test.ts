import { describe, expect, it } from "vitest";
import { statusBadge, statusColors } from "./status-colors";

describe("statusBadge", () => {
  it("maps success statuses", () => {
    for (const s of ["indexed", "completed", "connected"]) {
      expect(statusBadge(s)).toBe(statusColors.success.badge);
    }
  });

  it("maps error statuses", () => {
    for (const s of ["failed", "removed"]) {
      expect(statusBadge(s)).toBe(statusColors.error.badge);
    }
  });

  it("maps in-progress statuses", () => {
    for (const s of ["pending", "running", "connecting"]) {
      expect(statusBadge(s)).toBe(statusColors.warning.badge);
    }
  });

  it("falls back to neutral for unknown statuses", () => {
    expect(statusBadge("mystery")).toBe(statusColors.neutral.badge);
  });
});
