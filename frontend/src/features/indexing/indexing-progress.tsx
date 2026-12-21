"use client";

import { useEffect } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { agentClient } from "@/features/local-agent/agent-client";
import { useWorkspaceId } from "@/features/auth/auth-store";

const STAGE_LABEL: Record<string, string> = {
  scan: "파일 탐색",
  parse: "텍스트 추출",
  chunk: "청킹",
  embed: "임베딩 생성",
  store: "벡터 저장",
};

export function IndexingProgress({
  onComplete,
}: {
  onComplete: () => void;
}) {
  const workspaceId = useWorkspaceId();
  const start = useMutation({
    mutationFn: () => agentClient.startIndexing(workspaceId),
  });

  const status = useQuery({
    queryKey: ["indexing-status"],
    queryFn: () => agentClient.indexingStatus(),
    refetchInterval: (q) =>
      q.state.data?.state === "running" ? 800 : false,
  });

  useEffect(() => {
    if (status.data?.state === "idle" && !start.isPending && !start.isSuccess) {
      start.mutate();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [status.data?.state]);

  const s = status.data;
  const pct =
    s && s.total_files > 0
      ? Math.round(((s.processed_files + s.failed_files) / s.total_files) * 100)
      : 0;

  return (
    <div className="flex flex-col gap-5">
      <div className="flex items-center justify-between text-sm">
        <span className="font-medium">
          {s?.state === "running"
            ? `${STAGE_LABEL[s.current_stage ?? "scan"] ?? "처리"} 중`
            : s?.state === "completed"
              ? "색인 완료"
              : s?.state === "failed"
                ? "색인 실패"
                : "대기 중"}
        </span>
        <span className="text-zinc-500">{pct}%</span>
      </div>

      <div className="h-2 overflow-hidden rounded-full bg-zinc-200 dark:bg-zinc-800">
        <div
          className="h-full bg-foreground transition-all duration-500"
          style={{ width: `${pct}%` }}
        />
      </div>

      <div className="grid grid-cols-3 gap-3 text-center text-sm">
        <Stat label="발견한 파일" value={s?.total_files ?? 0} />
        <Stat label="색인 완료" value={s?.processed_files ?? 0} />
        <Stat label="오류" value={s?.failed_files ?? 0} />
      </div>

      {s?.current_file && (
        <p className="truncate font-mono text-xs text-zinc-500">
          {s.current_file}
        </p>
      )}

      {s?.state === "completed" && (
        <button
          onClick={onComplete}
          className="w-fit rounded-full bg-foreground px-5 py-2.5 text-sm font-medium text-background"
        >
          계속
        </button>
      )}
    </div>
  );
}

function Stat({ label, value }: { label: string; value: number }) {
  return (
    <div className="rounded-lg border border-zinc-200 p-3 dark:border-zinc-800">
      <div className="text-xl font-semibold">{value}</div>
      <div className="text-xs text-zinc-500">{label}</div>
    </div>
  );
}
