"use client";

import { create } from "zustand";
import { persist } from "zustand/middleware";
import { DEFAULT_WORKSPACE_ID } from "@/lib/workspace";

interface AuthState {
  token: string | null;
  userId: string | null;
  workspaceId: string | null;
  setAuth: (token: string, userId: string, workspaceId: string | null) => void;
  clear: () => void;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      token: null,
      userId: null,
      workspaceId: null,
      setAuth: (token, userId, workspaceId) =>
        set({ token, userId, workspaceId }),
      clear: () => set({ token: null, userId: null, workspaceId: null }),
    }),
    { name: "localmind-auth" }
  )
);

/** Logged-in workspace when available, otherwise the single-user dev id. */
export function useWorkspaceId(): string {
  const workspaceId = useAuthStore((s) => s.workspaceId);
  return workspaceId ?? DEFAULT_WORKSPACE_ID;
}
