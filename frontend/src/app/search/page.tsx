"use client";

import { useState } from "react";
import Link from "next/link";
import { useAsk } from "@/features/ai-search/use-ask";
import { SourceList } from "@/features/ai-search/source-list";

export default function SearchPage() {
  const { state, ask, nodeLabel } = useAsk();
  const [question, setQuestion] = useState("");

  const submit = () => {
    const q = question.trim();
    if (q) ask(q);
  };

  return (
    <main className="mx-auto grid w-full max-w-6xl flex-1 grid-cols-1 gap-8 px-6 py-10 lg:grid-cols-[1fr_320px]">
      <section className="flex flex-col gap-6">
        <div className="flex items-center justify-between">
          <Link href="/" className="text-sm font-semibold">
            LocalMind
          </Link>
          <Link
            href="/onboarding"
            className="text-xs text-zinc-500 hover:underline"
          >
            폴더 관리
          </Link>
        </div>

        <div className="flex gap-2">
          <input
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && submit()}
            placeholder="예: 이 프로젝트에서 인증 토큰은 어떻게 관리하고 있어?"
            className="flex-1 rounded-full border border-zinc-300 bg-transparent px-5 py-3 text-sm outline-none focus:border-foreground dark:border-zinc-700"
          />
          <button
            onClick={submit}
            disabled={state.phase === "searching" || state.phase === "answering"}
            className="rounded-full bg-foreground px-6 py-3 text-sm font-medium text-background disabled:opacity-40"
          >
            검색
          </button>
        </div>

        {state.currentNode && (
          <p className="text-sm text-zinc-500">
            {nodeLabel(state.currentNode)}…
          </p>
        )}

        {state.answer && (
          <article className="whitespace-pre-wrap rounded-lg border border-zinc-200 p-5 leading-7 dark:border-zinc-800">
            {state.answer}
            {state.phase === "answering" && (
              <span className="ml-1 inline-block h-4 w-2 animate-pulse bg-foreground align-middle" />
            )}
          </article>
        )}

        {state.error && (
          <p className="rounded-lg bg-red-500/10 p-4 text-sm text-red-600 dark:text-red-400">
            {state.error}
          </p>
        )}
      </section>

      <SourceList sources={state.sources} />
    </main>
  );
}
