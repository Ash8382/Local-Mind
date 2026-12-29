"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { agentClient } from "@/features/local-agent/agent-client";
import { statusColors } from "@/lib/status-colors";
import { useWorkspaceId } from "@/features/auth/auth-store";

const SUGGESTED = ["~/Documents", "~/Desktop", "~/Downloads", "~/Projects"];

export function FolderSelector() {
  const queryClient = useQueryClient();
  const workspaceId = useWorkspaceId();
  const [input, setInput] = useState("");
  const [error, setError] = useState<string | null>(null);

  const folders = useQuery({
    queryKey: ["folders"],
    queryFn: () => agentClient.listFolders(workspaceId),
  });

  const register = useMutation({
    mutationFn: (path: string) =>
      agentClient.registerFolder(workspaceId, path),
    onSuccess: () => {
      setInput("");
      setError(null);
      queryClient.invalidateQueries({ queryKey: ["folders"] });
    },
    onError: (e) => setError(e.message),
  });

  const revoke = useMutation({
    mutationFn: ({ id, purge }: { id: string; purge: boolean }) =>
      agentClient.revokeFolder(id, purge),
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: ["folders"] }),
  });

  const onRevoke = (id: string, path: string) => {
    const purge = window.confirm(
      `${path}\n\n연결을 해제하면서 색인 데이터도 함께 삭제할까요?\n` +
        "(취소를 누르면 폴더 연결만 해제되고 인덱스는 보존됩니다)"
    );
    revoke.mutate({ id, purge });
  };

  return (
    <div className="flex flex-col gap-4">
      <div className="flex gap-2">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) =>
            e.key === "Enter" && input.trim() && register.mutate(input.trim())
          }
          placeholder="/Users/me/Documents 또는 ~/Projects"
          className="flex-1 rounded-lg border border-zinc-300 bg-transparent px-4 py-2.5 text-sm outline-none focus:border-foreground dark:border-zinc-700"
        />
        <button
          onClick={() => input.trim() && register.mutate(input.trim())}
          disabled={register.isPending || !input.trim()}
          className="rounded-lg bg-foreground px-4 py-2.5 text-sm font-medium text-background disabled:opacity-40"
        >
          폴더 연결
        </button>
      </div>

      <div className="flex flex-wrap gap-2">
        {SUGGESTED.map((p) => (
          <button
            key={p}
            onClick={() => register.mutate(p)}
            className="rounded-full border border-zinc-300 px-3 py-1.5 text-xs text-zinc-600 hover:border-foreground dark:border-zinc-700 dark:text-zinc-400"
          >
            + {p}
          </button>
        ))}
      </div>

      {error && (
        <p className={`rounded-lg p-3 text-sm ${statusColors.error.box}`}>
          {error}
        </p>
      )}

      <ul className="flex flex-col divide-y divide-zinc-200 rounded-lg border border-zinc-200 dark:divide-zinc-800 dark:border-zinc-800">
        {(folders.data ?? []).length === 0 && (
          <li className="p-4 text-sm text-zinc-500">
            연결된 폴더가 없습니다.
          </li>
        )}
        {(folders.data ?? []).map((f) => (
          <li
            key={f.id}
            className="flex items-center justify-between gap-4 p-4 text-sm"
          >
            <div>
              <div className="font-medium">{f.path.split("/").pop()}</div>
              <div className="font-mono text-xs text-zinc-500">{f.path}</div>
            </div>
            <button
              onClick={() => onRevoke(f.id, f.path)}
              className={`text-xs ${statusColors.error.text} hover:underline`}
            >
              연결 해제
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}
