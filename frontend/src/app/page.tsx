"use client";

import Link from "next/link";
import { useAgentConnection } from "@/features/local-agent/use-agent-connection";
import { statusColors } from "@/lib/status-colors";

const STATUS_LABEL = {
  connecting: "로컬 에이전트 연결 확인 중…",
  connected: "로컬 에이전트 연결됨",
  disconnected: "로컬 에이전트 미연결",
} as const;

export default function Home() {
  const { status } = useAgentConnection();

  return (
    <main className="flex flex-1 flex-col items-center justify-center gap-8 px-6 text-center">
      <div className="text-xs font-medium uppercase tracking-widest text-zinc-500">
        LocalMind
      </div>
      <h1 className="max-w-2xl text-4xl font-bold leading-tight tracking-tight sm:text-5xl">
        내 컴퓨터에 있는 지식을
        <br />
        검색하세요.
      </h1>
      <p className="max-w-md text-lg text-zinc-600 dark:text-zinc-400">
        파일을 하나씩 열어보지 않아도 됩니다. 문서의 내용을 이해하는 AI가
        필요한 정보를 찾아드립니다.
      </p>

      <Link
        href={status === "connected" ? "/onboarding" : "/onboarding"}
        className="rounded-full bg-foreground px-8 py-4 text-lg font-medium text-background transition-opacity hover:opacity-80"
      >
        내 컴퓨터 검색 시작
      </Link>

      <div className="flex items-center gap-2 text-sm text-zinc-500">
        <span
          className={`inline-block h-2 w-2 rounded-full ${
            status === "connected"
              ? statusColors.success.dot
              : status === "connecting"
                ? statusColors.warning.dot
                : statusColors.error.dot
          }`}
        />
        {STATUS_LABEL[status]}
      </div>

      <p className="max-w-sm text-xs text-zinc-400">
        파일은 사용자가 허용한 폴더에서만 읽기 전용으로 탐색합니다. 원본과
        검색 인덱스는 내 컴퓨터에 보관됩니다.
      </p>
    </main>
  );
}
