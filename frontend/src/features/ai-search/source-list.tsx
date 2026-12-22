"use client";

import {
  agentClient,
  type SourceChunk,
} from "@/features/local-agent/agent-client";

export function SourceList({ sources }: { sources: SourceChunk[] }) {
  if (sources.length === 0) return null;

  return (
    <aside className="flex flex-col gap-3">
      <h3 className="text-sm font-semibold text-zinc-500">출처</h3>
      {sources.map((s, i) => (
        <div
          key={s.chunk_id}
          id={`source-${i + 1}`}
          className="rounded-lg border border-zinc-200 p-3 text-sm transition-shadow dark:border-zinc-800"
        >
          <div className="flex items-baseline justify-between gap-2">
            <span className="font-medium">
              [{i + 1}] {s.file_name}
            </span>
            <span className="text-xs text-zinc-400">
              {(s.score * 100).toFixed(0)}%
            </span>
          </div>
          <div className="mt-0.5 flex items-center justify-between gap-2 font-mono text-xs text-zinc-500">
            <span className="truncate">
              {s.path}
              {s.page_number != null && ` · p.${s.page_number}`}
            </span>
            <button
              onClick={() =>
                agentClient
                  .openDocument(s.document_id)
                  .catch(() => alert("파일을 열 수 없습니다."))
              }
              className="shrink-0 hover:underline"
            >
              열기
            </button>
          </div>
          <p className="mt-2 line-clamp-3 text-xs text-zinc-600 dark:text-zinc-400">
            {s.content}
          </p>
        </div>
      ))}
    </aside>
  );
}
