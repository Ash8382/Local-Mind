"use client";

import { useCallback, useState } from "react";
import {
  streamQuery,
  type HistoryMessage,
  type SourceChunk,
} from "@/features/local-agent/agent-client";
import { streamQueryViaBackend } from "@/features/backend/backend-client";
import { useAuthStore, useWorkspaceId } from "@/features/auth/auth-store";

export interface AskState {
  phase: "idle" | "searching" | "answering" | "done" | "error";
  currentNode: string | null;
  answer: string;
  sources: SourceChunk[];
  error: string | null;
}

const NODE_LABEL: Record<string, string> = {
  analyze_query: "질문 분석 중",
  embed_and_search: "문서 검색 중",
  rerank: "결과 재정렬 중",
  rewrite_query: "검색 질의 재작성 중",
  build_context: "근거 수집 중",
  generate_answer: "답변 생성 중",
  validate_citations: "출처 검증 중",
};

export function useAsk() {
  const workspaceId = useWorkspaceId();
  const token = useAuthStore((s) => s.token);
  const [state, setState] = useState<AskState>({
    phase: "idle",
    currentNode: null,
    answer: "",
    sources: [],
    error: null,
  });

  const ask = useCallback(
    async (question: string, history: HistoryMessage[] = []) => {
      setState({
        phase: "searching",
        currentNode: null,
        answer: "",
        sources: [],
        error: null,
      });
      try {
        // Logged-in users go through the backend proxy (JWT-protected);
        // local mode talks to the agent directly with the dev token.
        const stream = token
          ? streamQueryViaBackend(workspaceId, question, history)
          : streamQuery(workspaceId, question, history);
        for await (const ev of stream) {
          setState((prev) => {
            switch (ev.event) {
              case "status":
                return {
                  ...prev,
                  currentNode: ev.node,
                  phase:
                    ev.node === "generate_answer" ? "answering" : "searching",
                };
              case "token":
                return {
                  ...prev,
                  phase: "answering",
                  answer: prev.answer + ev.text,
                };
              case "sources":
                return { ...prev, sources: ev.sources };
              case "done":
                return { ...prev, phase: "done", currentNode: null };
              case "error":
                return { ...prev, phase: "error", error: ev.message };
            }
          });
        }
      } catch (e) {
        setState((prev) => ({
          ...prev,
          phase: "error",
          error: e instanceof Error ? e.message : "unknown error",
        }));
      }
    },
    [workspaceId, token]
  );

  return { state, ask, nodeLabel: (n: string) => NODE_LABEL[n] ?? n };
}
