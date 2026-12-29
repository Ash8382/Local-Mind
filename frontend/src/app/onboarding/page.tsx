"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { useAgentConnection } from "@/features/local-agent/use-agent-connection";
import { FolderSelector } from "@/features/folder-manager/folder-selector";
import { IndexingProgress } from "@/features/indexing/indexing-progress";
import { statusColors } from "@/lib/status-colors";

const STEPS = ["연결 준비", "폴더 선택", "파일 분석", "검색 준비 완료"] as const;

export default function OnboardingPage() {
  const router = useRouter();
  const { status, refetch } = useAgentConnection();
  const [step, setStep] = useState(0);

  return (
    <main className="mx-auto flex w-full max-w-2xl flex-1 flex-col gap-8 px-6 py-16">
      <ol className="flex items-center gap-2 text-xs text-zinc-500">
        {STEPS.map((label, i) => (
          <li key={label} className="flex items-center gap-2">
            <span
              className={`flex h-6 w-6 items-center justify-center rounded-full border text-[11px] ${
                i <= step
                  ? "border-foreground bg-foreground text-background"
                  : "border-zinc-300 dark:border-zinc-700"
              }`}
            >
              {i + 1}
            </span>
            <span className={i === step ? "text-foreground" : ""}>
              {label}
            </span>
            {i < STEPS.length - 1 && <span className="text-zinc-300">→</span>}
          </li>
        ))}
      </ol>

      {step === 0 && (
        <section className="flex flex-col gap-6">
          <h1 className="text-2xl font-bold">로컬 에이전트 연결</h1>
          <p className="text-zinc-600 dark:text-zinc-400">
            LocalMind는 내 컴퓨터에서 실행되는 로컬 에이전트를 통해 파일을
            읽습니다. 에이전트는 127.0.0.1에만 바인딩되며, 허용한 폴더만 읽기
            전용으로 탐색합니다.
          </p>
          <div
            className={`rounded-lg border p-4 text-sm ${
              status === "connected"
                ? statusColors.success.box
                : "border-zinc-200 dark:border-zinc-800"
            }`}
          >
            {status === "connected" && "내 컴퓨터와 연결되었습니다."}
            {status === "connecting" && "연결 확인 중…"}
            {status === "disconnected" && (
              <div className="flex flex-col gap-2">
                <p>로컬 에이전트에 연결할 수 없습니다.</p>
                <code className="rounded bg-zinc-100 p-2 font-mono text-xs dark:bg-zinc-900">
                  cd agent && pip install -e . && python -m app.main
                </code>
              </div>
            )}
          </div>
          <div className="flex gap-3">
            <button
              onClick={() => refetch()}
              className="rounded-full border border-zinc-300 px-5 py-2.5 text-sm dark:border-zinc-700"
            >
              다시 연결
            </button>
            <button
              onClick={() => setStep(1)}
              disabled={status !== "connected"}
              className="rounded-full bg-foreground px-5 py-2.5 text-sm font-medium text-background disabled:opacity-40"
            >
              다음: 폴더 선택
            </button>
          </div>
        </section>
      )}

      {step === 1 && (
        <section className="flex flex-col gap-6">
          <h1 className="text-2xl font-bold">검색할 폴더 선택</h1>
          <p className="text-zinc-600 dark:text-zinc-400">
            선택한 폴더만 검색 대상으로 등록됩니다. 언제든 연결을 해제할 수
            있습니다.
          </p>
          <FolderSelector />
          <button
            onClick={() => setStep(2)}
            className="w-fit rounded-full bg-foreground px-5 py-2.5 text-sm font-medium text-background"
          >
            다음: 파일 분석
          </button>
        </section>
      )}

      {step === 2 && (
        <section className="flex flex-col gap-6">
          <h1 className="text-2xl font-bold">문서 분석</h1>
          <IndexingProgress onComplete={() => setStep(3)} />
        </section>
      )}

      {step === 3 && (
        <section className="flex flex-col gap-6">
          <h1 className="text-2xl font-bold">검색 준비 완료</h1>
          <p className="text-zinc-600 dark:text-zinc-400">
            이제 자연어로 질문하면 색인된 문서를 근거로 AI가 답변합니다.
          </p>
          <button
            onClick={() => router.push("/search")}
            className="w-fit rounded-full bg-foreground px-6 py-3 font-medium text-background"
          >
            AI 검색 시작하기
          </button>
        </section>
      )}
    </main>
  );
}
