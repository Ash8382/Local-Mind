const AGENT_URL =
  process.env.NEXT_PUBLIC_AGENT_URL ?? "http://localhost:8000";
const AGENT_TOKEN = process.env.NEXT_PUBLIC_AGENT_TOKEN ?? "dev-secret";

function headers(): HeadersInit {
  return {
    "Content-Type": "application/json",
    Authorization: `Bearer ${AGENT_TOKEN}`,
  };
}

export interface HealthResponse {
  status: string;
  service: string;
}

export interface HealthDetail extends HealthResponse {
  db: boolean;
  embedding_model: string;
  llm_provider: string;
  supported_extensions: string[];
}

export interface IndexedFolder {
  id: string;
  workspace_id: string;
  path: string;
  status: string;
  created_at: string;
}

export interface IndexingStatus {
  state: "idle" | "running" | "completed" | "failed";
  total_files: number;
  processed_files: number;
  failed_files: number;
  skipped_files: number;
  current_file: string | null;
  current_stage: "scan" | "parse" | "chunk" | "embed" | "store" | null;
  started_at: string | null;
  finished_at: string | null;
}

export interface IndexedDocument {
  id: string;
  file_name: string;
  path: string;
  extension: string;
  size_bytes: number;
  status: string;
  error_message: string | null;
  updated_at: string;
}

export interface SourceChunk {
  chunk_id: string;
  document_id: string;
  file_name: string;
  path: string;
  page_number: number | null;
  chunk_index: number;
  content: string;
  score: number;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${AGENT_URL}${path}`, {
    ...init,
    headers: { ...headers(), ...init?.headers },
  });
  if (!res.ok) {
    throw new Error(`agent error ${res.status}: ${await res.text()}`);
  }
  return res.status === 204 ? (undefined as T) : res.json();
}

export const agentClient = {
  health: () => request<HealthResponse>("/api/health"),
  healthDetail: () => request<HealthDetail>("/api/health/detail"),

  listFolders: (workspaceId: string) =>
    request<IndexedFolder[]>(`/api/folders?workspace_id=${workspaceId}`),
  registerFolder: (workspaceId: string, path: string) =>
    request<{ id: string; path: string }>("/api/folders", {
      method: "POST",
      body: JSON.stringify({ workspace_id: workspaceId, path }),
    }),
  revokeFolder: (folderId: string, purge = false) =>
    request<void>(`/api/folders/${folderId}?purge=${purge}`, {
      method: "DELETE",
    }),

  startIndexing: (workspaceId: string) =>
    request<IndexingStatus>(
      `/api/indexing/start?workspace_id=${workspaceId}`,
      { method: "POST" }
    ),
  indexingStatus: () => request<IndexingStatus>("/api/indexing/status"),

  listDocuments: (workspaceId: string, status?: string) =>
    request<IndexedDocument[]>(
      `/api/documents?workspace_id=${workspaceId}${
        status ? `&status=${status}` : ""
      }`
    ),
  openDocument: (documentId: string) =>
    request<void>(`/api/documents/${documentId}/open`, { method: "POST" }),
};

export type StreamEvent =
  | { event: "status"; node: string }
  | { event: "token"; text: string }
  | { event: "sources"; sources: SourceChunk[] }
  | { event: "done" }
  | { event: "error"; message: string };

export interface HistoryMessage {
  role: "user" | "assistant";
  content: string;
}

/** POST-based SSE stream (EventSource only supports GET). */
export async function* streamQuery(
  workspaceId: string,
  question: string,
  history: HistoryMessage[] = []
): AsyncGenerator<StreamEvent> {
  const res = await fetch(`${AGENT_URL}/api/query/stream`, {
    method: "POST",
    headers: headers(),
    body: JSON.stringify({
      workspace_id: workspaceId,
      question,
      history,
    }),
  });
  if (!res.ok || !res.body) {
    yield { event: "error", message: `agent error ${res.status}` };
    return;
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    const parts = buffer.split("\n\n");
    buffer = parts.pop() ?? "";
    for (const part of parts) {
      const eventLine = part.match(/^event: (.+)$/m)?.[1];
      const dataLine = part.match(/^data: (.*)$/m)?.[1];
      if (!eventLine || dataLine === undefined) continue;
      const data = JSON.parse(dataLine);
      switch (eventLine) {
        case "status":
          yield { event: "status", node: data.node };
          break;
        case "token":
          yield { event: "token", text: data.text };
          break;
        case "sources":
          yield { event: "sources", sources: data };
          break;
        case "done":
          yield { event: "done" };
          return;
        case "error":
          yield { event: "error", message: data.message };
          return;
      }
    }
  }
}
