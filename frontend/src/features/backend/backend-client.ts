"use client";

import { useAuthStore } from "@/features/auth/auth-store";
import { consumeSse, type StreamEvent } from "@/features/local-agent/sse";
import type { HistoryMessage } from "@/features/local-agent/agent-client";

const API_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8080";

function headers(auth = true): HeadersInit {
  const h: HeadersInit = { "Content-Type": "application/json" };
  const token = useAuthStore.getState().token;
  if (auth && token) h.Authorization = `Bearer ${token}`;
  return h;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    ...init,
    headers: { ...headers(), ...init?.headers },
  });
  if (!res.ok) throw new Error(`api error ${res.status}`);
  return res.status === 204 ? (undefined as T) : res.json();
}

export interface AuthResponse {
  token: string;
  userId: string;
  workspaceId: string | null;
}

export interface Conversation {
  id: string;
  title: string | null;
  createdAt: string;
}

export interface SourceView {
  chunkId: string;
  score: number | null;
  fileName: string;
  path: string;
  pageNumber: number | null;
}

export interface ConversationMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  sources: SourceView[];
}

export const backendClient = {
  signup: (email: string, password: string, name?: string) =>
    request<AuthResponse>("/api/auth/signup", {
      method: "POST",
      body: JSON.stringify({ email, password, name }),
    }),
  login: (email: string, password: string) =>
    request<AuthResponse>("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),

  listConversations: (workspaceId: string) =>
    request<Conversation[]>(`/api/conversations?workspaceId=${workspaceId}`),
  createConversation: (workspaceId: string, title: string) =>
    request<Conversation>("/api/conversations", {
      method: "POST",
      body: JSON.stringify({ workspaceId, title }),
    }),
  getMessages: (conversationId: string) =>
    request<ConversationMessage[]>(
      `/api/conversations/${conversationId}/messages`
    ),
  saveTurn: (
    conversationId: string,
    question: string,
    answer: string,
    sources: { chunkId: string; score: number | null }[]
  ) =>
    request<void>(`/api/conversations/${conversationId}/turn`, {
      method: "POST",
      body: JSON.stringify({ question, answer, sources }),
    }),
  renameConversation: (conversationId: string, title: string) =>
    request<Conversation>(`/api/conversations/${conversationId}`, {
      method: "PATCH",
      body: JSON.stringify({ title }),
    }),
  deleteConversation: (conversationId: string) =>
    request<void>(`/api/conversations/${conversationId}`, {
      method: "DELETE",
    }),
};

/**
 * Streams a RAG query through the backend proxy — the agent's shared secret
 * stays server-side and the call is protected by the user's JWT instead.
 */
export async function* streamQueryViaBackend(
  workspaceId: string,
  question: string,
  history: HistoryMessage[] = []
): AsyncGenerator<StreamEvent> {
  const res = await fetch(`${API_URL}/api/agent/query/stream`, {
    method: "POST",
    headers: headers(),
    body: JSON.stringify({ workspaceId, question, history }),
  });
  yield* consumeSse(res);
}
