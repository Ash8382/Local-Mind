"use client";

import { useQuery } from "@tanstack/react-query";
import { agentClient } from "./agent-client";

export type AgentConnection =
  | "connecting"
  | "connected"
  | "disconnected";

export function useAgentConnection() {
  const query = useQuery({
    queryKey: ["agent-health"],
    queryFn: () => agentClient.health(),
    retry: false,
    refetchInterval: 5000,
  });

  const status: AgentConnection = query.isLoading
    ? "connecting"
    : query.isSuccess && query.data.status === "ok"
      ? "connected"
      : "disconnected";

  return { status, refetch: query.refetch };
}
