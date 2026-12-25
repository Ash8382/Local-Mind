"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { agentClient } from "@/features/local-agent/agent-client";
import { useAgentConnection } from "@/features/local-agent/use-agent-connection";
import { useAuthStore, useWorkspaceId } from "@/features/auth/auth-store";
import { backendClient } from "@/features/backend/backend-client";

const STAGE_LABEL: Record<string, string> = {
  scan: "파일 탐색",
  parse: "텍스트 추출",
  chunk: "청킹",
  embed: "임베딩 생성",
  store: "벡터 저장",
};

export default function DashboardPage() {
  const workspaceId = useWorkspaceId();
  const token = useAuthStore((s) => s.token);
  const { status: conn } = useAgentConnection();

  const docs = useQuery({
    queryKey: ["documents", workspaceId],
    queryFn: () => agentClient.listDocuments(workspaceId),
    enabled: conn === "connected",
  });
  const indexing = useQuery({
    queryKey: ["indexing-status"],
    queryFn: () => agentClient.indexingStatus(),
    enabled: conn === "connected",
    refetchInterval: (q) =>
      q.state.data?.state === "running" ? 1000 : false,
  });
  const runs = useQuery({
    queryKey: ["indexing-runs"],
    queryFn: () => agentClient.indexingRuns(5),
    enabled: conn === "connected",
  });
  const folders = useQuery({
    queryKey: ["folders"],
    queryFn: () => agentClient.listFolders(workspaceId),
    enabled: conn === "connected",
  });
  const detail = useQuery({
    queryKey: ["health-detail"],
    queryFn: () => agentClient.healthDetail(),
    enabled: conn === "connected",
  });
  const conversations = useQuery({
    queryKey: ["conversations", workspaceId],
    queryFn: () => backendClient.listConversations(workspaceId),
    enabled: !!token,
  });

  const all = docs.data ?? [];
  const byStatus = (s: string) => all.filter((d) => d.status === s).length;
  const totalBytes = all.reduce((acc, d) => acc + d.size_bytes, 0);
  const idx = indexing.data;

  return (
    <main className="mx-auto flex w-full max-w-4xl flex-1 flex-col gap-8 px-6 py-10">
      <div className="flex items-center justify-between">
        <Link href="/" className="text-sm font-semibold">
          LocalMind
        </Link>
        <nav className="flex gap-4 text-xs text-zinc-500">
          <Link href="/search" className="hover:underline">
            검색
          </Link>
          <Link href="/documents" className="hover:underline">
            문서
          </Link>
          <Link href="/onboarding" className="hover:underline">
            폴더 관리
          </Link>
        </nav>
      </div>

      <h1 className="text-2xl font-bold">대시보드</h1>

      {conn !== "connected" && (
        <div className="rounded-lg border border-zinc-200 p-4 text-sm text-zinc-600 dark:border-zinc-800 dark:text-zinc-400">
          로컬 에이전트에 연결되지 않았습니다.{" "}
          <Link href="/onboarding" className="underline">
            연결하기
          </Link>
        </div>
      )}

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <Stat label="색인 문서" value={byStatus("indexed")} />
        <Stat label="처리 대기" value={byStatus("pending")} />
        <Stat label="실패" value={byStatus("failed")} />
        <Stat
          label="연결 폴더"
          value={(folders.data ?? []).length}
        />
      </div>

      {idx && idx.state === "running" && (
        <div className="rounded-lg border border-zinc-200 p-4 text-sm dark:border-zinc-800">
          <div className="font-medium">
            색인 진행 중 — {STAGE_LABEL[idx.current_stage ?? "scan"] ?? "처리"}
          </div>
          <div className="mt-1 text-xs text-zinc-500">
            {idx.processed_files}/{idx.total_files} 처리 · 실패{" "}
            {idx.failed_files}
            {idx.current_file && ` · ${idx.current_file}`}
          </div>
        </div>
      )}

      <section className="grid grid-cols-1 gap-6 sm:grid-cols-2">
        <div className="flex flex-col gap-2">
          <h2 className="text-sm font-semibold text-zinc-500">최근 문서</h2>
          <ul className="flex flex-col divide-y divide-zinc-200 rounded-lg border border-zinc-200 text-sm dark:divide-zinc-800 dark:border-zinc-800">
            {all.slice(0, 5).map((d) => (
              <li key={d.id} className="flex justify-between gap-3 p-3">
                <span className="truncate">{d.file_name}</span>
                <span className="shrink-0 text-xs text-zinc-400">
                  {d.status}
                </span>
              </li>
            ))}
            {all.length === 0 && (
              <li className="p-3 text-zinc-400">문서 없음</li>
            )}
          </ul>
          <Link
            href="/documents"
            className="text-xs text-zinc-500 hover:underline"
          >
            전체 문서 보기 →
          </Link>
        </div>

        <div className="flex flex-col gap-2">
          <h2 className="text-sm font-semibold text-zinc-500">최근 질문</h2>
          <ul className="flex flex-col divide-y divide-zinc-200 rounded-lg border border-zinc-200 text-sm dark:divide-zinc-800 dark:border-zinc-800">
            {(conversations.data ?? []).slice(0, 5).map((c) => (
              <li key={c.id} className="truncate p-3">
                {c.title ?? "제목 없음"}
              </li>
            ))}
            {(conversations.data ?? []).length === 0 && (
              <li className="p-3 text-zinc-400">
                {token ? "질문 없음" : "로그인 시 이력이 표시됩니다"}
              </li>
            )}
          </ul>
          <Link
            href="/search"
            className="text-xs text-zinc-500 hover:underline"
          >
            AI 검색으로 이동 →
          </Link>
        </div>
      </section>

      {detail.data && (
        <section className="flex flex-col gap-2">
          <h2 className="text-sm font-semibold text-zinc-500">에이전트 상태</h2>
          <div className="grid grid-cols-2 gap-3 rounded-lg border border-zinc-200 p-4 text-xs sm:grid-cols-4 dark:border-zinc-800">
            <InfoRow label="DB" value={detail.data.db ? "연결됨" : "오류"} />
            <InfoRow label="LLM" value={detail.data.llm_provider} />
            <InfoRow
              label="임베딩 모델"
              value={detail.data.embedding_model.split("/").pop() ?? ""}
            />
            <InfoRow
              label="지원 확장자"
              value={detail.data.supported_extensions.join(" ")}
            />
          </div>
        </section>
      )}

      {(runs.data ?? []).length > 0 && (
        <section className="flex flex-col gap-2">
          <h2 className="text-sm font-semibold text-zinc-500">
            최근 색인 실행
          </h2>
          <ul className="flex flex-col divide-y divide-zinc-200 rounded-lg border border-zinc-200 text-xs dark:divide-zinc-800 dark:border-zinc-800">
            {(runs.data ?? []).map((r) => (
              <li
                key={r.id}
                className="flex items-center justify-between gap-3 p-3"
              >
                <div className="flex items-center gap-2">
                  <RunBadge status={r.status} />
                  <span className="text-zinc-500">
                    {new Date(r.started_at).toLocaleString("ko-KR")}
                  </span>
                </div>
                <span className="text-zinc-400">
                  {r.detail && Object.keys(r.detail).length > 0
                    ? JSON.stringify(r.detail)
                    : r.agent}
                </span>
              </li>
            ))}
          </ul>
        </section>
      )}

      <p className="text-xs text-zinc-400">
        색인 데이터 {(totalBytes / (1 << 20)).toFixed(1)} MB · 최근 색인{" "}
        {idx?.finished_at
          ? new Date(idx.finished_at).toLocaleString("ko-KR")
          : "-"}
      </p>
    </main>
  );
}

function InfoRow({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <div className="text-zinc-400">{label}</div>
      <div className="mt-0.5 break-words font-medium">{value}</div>
    </div>
  );
}

function RunBadge({ status }: { status: string }) {
  const color =
    status === "completed"
      ? "bg-green-500/15 text-green-600 dark:text-green-400"
      : status === "failed"
        ? "bg-red-500/15 text-red-600 dark:text-red-400"
        : "bg-zinc-500/15 text-zinc-500";
  return (
    <span className={`rounded-full px-2 py-0.5 font-medium ${color}`}>
      {status}
    </span>
  );
}

function Stat({ label, value }: { label: string; value: number }) {
  return (
    <div className="rounded-lg border border-zinc-200 p-4 dark:border-zinc-800">
      <div className="text-2xl font-semibold">{value}</div>
      <div className="text-xs text-zinc-500">{label}</div>
    </div>
  );
}
