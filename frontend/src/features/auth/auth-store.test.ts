import { describe, expect, it, beforeEach } from "vitest";
import { useAuthStore } from "./auth-store";
import { DEFAULT_WORKSPACE_ID } from "@/lib/workspace";

describe("auth-store", () => {
  beforeEach(() => {
    useAuthStore.getState().clear();
  });

  it("starts logged out", () => {
    const s = useAuthStore.getState();
    expect(s.token).toBeNull();
    expect(s.userId).toBeNull();
    expect(s.workspaceId).toBeNull();
  });

  it("setAuth stores token, userId and workspaceId", () => {
    useAuthStore.getState().setAuth("jwt-token", "u-1", "w-1");
    const s = useAuthStore.getState();
    expect(s.token).toBe("jwt-token");
    expect(s.userId).toBe("u-1");
    expect(s.workspaceId).toBe("w-1");
  });

  it("clear resets to logged out", () => {
    useAuthStore.getState().setAuth("jwt-token", "u-1", "w-1");
    useAuthStore.getState().clear();
    expect(useAuthStore.getState().token).toBeNull();
  });
});

describe("workspace fallback", () => {
  it("DEFAULT_WORKSPACE_ID is the fixed dev workspace", () => {
    // useWorkspaceId falls back to this when logged out.
    expect(DEFAULT_WORKSPACE_ID).toBe("00000000-0000-0000-0000-000000000001");
  });
});
