"use client";

import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { agentClient } from "@/features/local-agent/agent-client";
import { statusBadge, statusColors } from "@/lib/status-colors";
import { useWorkspaceId } from "@/features/auth/auth-store";

const STATUS_LABEL: Record<string, string> = {
  indexed: "색인됨",
  pending: "대기",
  failed: "실패",
  removed: "삭제됨",
};

function formatSize(bytes: number): string {
  if (bytes > 1 << 20) return `${(bytes / (1 << 20)).toFixed(1)} MB`;
  if (bytes > 1 << 10) return `${(bytes / (1 << 10)).toFixed(0)} KB`;
  return `${bytes} B`;
}

function ChunkList({ documentId }: { documentId: string }) {
  const chunks = useQuery({
    queryKey: ["chunks", documentId],
    queryFn: () => agentClient.listDocumentChunks(documentId),
  });

  if (chunks.isLoading) {
    return <p className="px-4 pb-3 text-xs text-zinc-400">불러오는 중…</p>;
  }
  if (chunks.isError) {
    return (
      <p className={`px-4 pb-3 text-xs ${statusColors.error.text}`}>
        청크를 불러오지 못했습니다.
      </p>
    );
  }
  return (
    <ul className="flex max-h-72 flex-col gap-2 overflow-y-auto px-4 pb-4">
      {(chunks.data ?? []).map((c) => (
        <li
          key={c.id}
          className="rounded-md bg-zinc-50 p-3 text-xs leading-5 text-zinc-600 dark:bg-zinc-900 dark:text-zinc-400"
        >
          <div className="mb-1 font-mono text-[10px] text-zinc-400">
            #{c.chunk_index}
            {c.page_number != null && ` · p.${c.page_number}`}
          </div>
          <p className="whitespace-pre-wrap">{c.content}</p>
        </li>
      ))}
      {(chunks.data ?? []).length === 0 && (
        <li className="text-zinc-400">청크 없음</li>
      )}
    </ul>
  );
}

export default function DocumentsPage() {
  const workspaceId = useWorkspaceId();
  const queryClient = useQueryClient();
  const [expandedId, setExpandedId] = useState<string | null>(null);
  const docs = useQuery({
    queryKey: ["documents", workspaceId],
    queryFn: () => agentClient.listDocuments(workspaceId),
  });
  const open = (id: string) =>
    agentClient.openDocument(id).catch(() => alert("파일을 열 수 없습니다."));
  const reindex = async (id: string) => {
    try {
      await agentClient.reindexDocument(id);
    } catch {
      alert("재색인에 실패했습니다.");
    }
    queryClient.invalidateQueries({ queryKey: ["documents"] });
  };
  const remove = async (d: { id: string; file_name: string }) => {
    if (!confirm(`"${d.file_name}"을(를) 인덱스에서 삭제할까요?`)) return;
    await agentClient.deleteDocument(d.id);
    queryClient.invalidateQueries({ queryKey: ["documents"] });
  };

  return (
    <main className="mx-auto flex w-full max-w-4xl flex-1 flex-col gap-6 px-6 py-10">
      <div className="flex items-center justify-between">
        <Link href="/" className="text-sm font-semibold">
          LocalMind
        </Link>
        <nav className="flex gap-4 text-xs text-zinc-500">
            <Link href="/dashboard" className="hover:underline">
              대시보드
            </Link>
          <Link href="/search" className="hover:underline">
            검색
          </Link>
          <Link href="/onboarding" className="hover:underline">
            폴더 관리
          </Link>
        </nav>
      </div>

      <h1 className="text-2xl font-bold">색인된 문서</h1>

      <ul className="flex flex-col divide-y divide-zinc-200 rounded-lg border border-zinc-200 dark:divide-zinc-800 dark:border-zinc-800">
        {(docs.data ?? []).length === 0 && (
          <li className="p-6 text-sm text-zinc-500">
            색인된 문서가 없습니다.{" "}
            <Link href="/onboarding" className="underline">
              폴더를 연결
            </Link>
            해 보세요.
          </li>
        )}
        {(docs.data ?? []).map((d) => (
          <li key={d.id} className="text-sm">
            <div className="flex items-center gap-4 p-4">
              <button
                onClick={() =>
                  setExpandedId(expandedId === d.id ? null : d.id)
                }
                className="min-w-0 flex-1 text-left"
              >
                <div className="truncate font-medium">{d.file_name}</div>
                <div className="truncate font-mono text-xs text-zinc-500">
                  {d.path}
                </div>
                {d.error_message && (
                  <div className={`text-xs ${statusColors.error.text}`}>
                    {d.error_message}
                  </div>
                )}
              </button>
              <span className="text-xs text-zinc-400">
                {formatSize(d.size_bytes)}
              </span>
              <span
                className={`rounded-full px-2 py-0.5 text-xs ${statusBadge(d.status)}`}
              >
                {STATUS_LABEL[d.status] ?? d.status}
              </span>
              {d.status === "indexed" && (
                <button
                  onClick={() => open(d.id)}
                  className="text-xs text-zinc-500 hover:underline"
                >
                  열기
                </button>
              )}
              {d.status === "failed" && (
                <button
                  onClick={() => reindex(d.id)}
                  className="text-xs text-zinc-500 hover:underline"
                >
                  재시도
                </button>
              )}
              <button
                onClick={() => remove(d)}
                className={`text-xs ${statusColors.error.text} hover:underline`}
              >
                삭제
              </button>
            </div>
            {expandedId === d.id && <ChunkList documentId={d.id} />}
          </li>
        ))}
      </ul>
    </main>
  );
}
