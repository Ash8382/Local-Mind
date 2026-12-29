"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useAsk } from "@/features/ai-search/use-ask";
import { SourceList } from "@/features/ai-search/source-list";
import { AnswerMarkdown } from "@/features/ai-search/answer-markdown";
import { agentClient } from "@/features/local-agent/agent-client";
import { useAgentConnection } from "@/features/local-agent/use-agent-connection";
import { statusColors } from "@/lib/status-colors";
import { useAuthStore, useWorkspaceId } from "@/features/auth/auth-store";
import {
  backendClient,
  type ConversationMessage,
  type SourceView,
} from "@/features/backend/backend-client";

export default function SearchPage() {
  const { state, ask, nodeLabel } = useAsk();
  const { status: conn } = useAgentConnection();
  const workspaceId = useWorkspaceId();
  const token = useAuthStore((s) => s.token);
  const clearAuth = useAuthStore((s) => s.clear);
  const queryClient = useQueryClient();

  const [question, setQuestion] = useState("");
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [history, setHistory] = useState<ConversationMessage[]>([]);
  const [renamingId, setRenamingId] = useState<string | null>(null);
  const lastQuestion = useRef("");

  const conversations = useQuery({
    queryKey: ["conversations", workspaceId],
    queryFn: () => backendClient.listConversations(workspaceId),
    enabled: !!token,
  });

  // Persist a completed turn when streaming finishes and append it to the
  // visible history so follow-up questions get conversation context.
  const saved = useRef(false);
  useEffect(() => {
    if (state.phase !== "done" || saved.current) return;
    saved.current = true;

    const turnSources: SourceView[] = state.sources.map((s) => ({
      chunkId: s.chunk_id,
      documentId: s.document_id,
      score: s.score,
      fileName: s.file_name,
      path: s.path,
      pageNumber: s.page_number,
    }));
    setHistory((prev) => [
      ...prev,
      {
        id: crypto.randomUUID(),
        role: "user",
        content: lastQuestion.current,
        sources: [],
      },
      {
        id: crypto.randomUUID(),
        role: "assistant",
        content: state.answer,
        sources: turnSources,
      },
    ]);

    if (!token) return;
    (async () => {
      try {
        let convId = conversationId;
        if (!convId) {
          const conv = await backendClient.createConversation(
            workspaceId,
            lastQuestion.current.slice(0, 50)
          );
          convId = conv.id;
          setConversationId(convId);
        }
        await backendClient.saveTurn(
          convId,
          lastQuestion.current,
          state.answer,
          state.sources.map((s) => ({
            chunkId: s.chunk_id,
            score: s.score,
          }))
        );
        queryClient.invalidateQueries({ queryKey: ["conversations"] });
      } catch {
        // history persistence is best-effort; the answer is already shown
      }
    })();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [state.phase]);

  const submit = () => {
    const q = question.trim();
    if (!q) return;
    lastQuestion.current = q;
    saved.current = false;
    setQuestion("");
    // Pass prior turns so the RAG can resolve follow-up references.
    ask(
      q,
      history.map((m) => ({ role: m.role, content: m.content }))
    );
  };

  const openConversation = async (id: string) => {
    setConversationId(id);
    setHistory(await backendClient.getMessages(id));
  };

  const newConversation = () => {
    setConversationId(null);
    setHistory([]);
    setRenamingId(null);
  };

  const submitRename = async (id: string, title: string) => {
    setRenamingId(null);
    const trimmed = title.trim();
    if (!trimmed) return;
    await backendClient.renameConversation(id, trimmed);
    queryClient.invalidateQueries({ queryKey: ["conversations"] });
  };

  const removeConversation = async (id: string) => {
    if (!confirm("이 대화를 삭제할까요?")) return;
    await backendClient.deleteConversation(id);
    if (conversationId === id) newConversation();
    queryClient.invalidateQueries({ queryKey: ["conversations"] });
  };

  return (
    <main className="mx-auto grid w-full max-w-6xl flex-1 grid-cols-1 gap-8 px-6 py-10 lg:grid-cols-[200px_1fr_300px]">
      <aside className="flex flex-col gap-3">
        <button
          onClick={newConversation}
          className="rounded-lg border border-zinc-300 px-3 py-2 text-sm dark:border-zinc-700"
        >
          + 새 대화
        </button>
        {token ? (
          <ul className="flex flex-col gap-1 text-sm">
            {(conversations.data ?? []).map((c) => (
              <li key={c.id} className="group flex items-center gap-1">
                {renamingId === c.id ? (
                  <input
                    autoFocus
                    defaultValue={c.title ?? ""}
                    onKeyDown={(e) => {
                      if (e.key === "Enter") submitRename(c.id, e.currentTarget.value);
                      if (e.key === "Escape") setRenamingId(null);
                    }}
                    onBlur={(e) => submitRename(c.id, e.target.value)}
                    className="w-full rounded-md border border-zinc-300 bg-transparent px-2 py-1.5 text-sm outline-none dark:border-zinc-700"
                  />
                ) : (
                  <>
                    <button
                      onClick={() => openConversation(c.id)}
                      className={`min-w-0 flex-1 truncate rounded-md px-2 py-1.5 text-left hover:bg-zinc-100 dark:hover:bg-zinc-800 ${
                        c.id === conversationId
                          ? "bg-zinc-100 dark:bg-zinc-800"
                          : ""
                      }`}
                    >
                      {c.title ?? "제목 없음"}
                    </button>
                    <button
                      onClick={() => setRenamingId(c.id)}
                      title="이름 변경"
                      className="hidden shrink-0 px-1 text-xs text-zinc-400 group-hover:block hover:text-zinc-600"
                    >
                      ✎
                    </button>
                    <button
                      onClick={() => removeConversation(c.id)}
                      title="삭제"
                      className={`hidden shrink-0 px-1 text-xs text-zinc-400 group-hover:block ${statusColors.error.hoverText}`}
                    >
                      ✕
                    </button>
                  </>
                )}
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-xs text-zinc-400">
            <Link href="/login" className="underline">
              로그인
            </Link>
            하면 대화 이력이 저장됩니다.
          </p>
        )}
      </aside>

      <section className="flex flex-col gap-6">
        <div className="flex items-center justify-between">
          <Link href="/" className="text-sm font-semibold">
            LocalMind
          </Link>
          <nav className="flex gap-4 text-xs text-zinc-500">
            <Link href="/dashboard" className="hover:underline">
              대시보드
            </Link>
            <Link href="/documents" className="hover:underline">
              문서
            </Link>
            <Link href="/onboarding" className="hover:underline">
              폴더 관리
            </Link>
            {token ? (
              <button onClick={clearAuth} className="hover:underline">
                로그아웃
              </button>
            ) : (
              <Link href="/login" className="hover:underline">
                로그인
              </Link>
            )}
          </nav>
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

        {history.map((m) => (
          <article
            key={m.id}
            className={`rounded-lg p-4 text-sm leading-7 ${
              m.role === "user"
                ? "ml-8 whitespace-pre-wrap bg-zinc-100 dark:bg-zinc-800"
                : "border border-zinc-200 dark:border-zinc-800"
            }`}
          >
            {m.role === "assistant" ? (
              <AnswerMarkdown content={m.content} />
            ) : (
              m.content
            )}
            {m.sources.length > 0 && (
              <div className="mt-2 flex flex-wrap gap-1.5">
                {m.sources.map((s) => (
                  <button
                    key={s.chunkId}
                    title={`${s.path} — 클릭하면 원본이 열립니다`}
                    onClick={() =>
                      agentClient
                        .openDocument(s.documentId)
                        .catch(() => alert("파일을 열 수 없습니다."))
                    }
                    className="rounded-full bg-zinc-100 px-2 py-0.5 text-xs text-zinc-600 hover:bg-zinc-200 dark:bg-zinc-800 dark:text-zinc-400 dark:hover:bg-zinc-700"
                  >
                    {s.fileName}
                    {s.pageNumber != null && ` p.${s.pageNumber}`}
                  </button>
                ))}
              </div>
            )}
          </article>
        ))}

        {state.answer && (
          <article className="rounded-lg border border-zinc-200 p-5 leading-7 dark:border-zinc-800">
            <AnswerMarkdown content={state.answer} />
            {state.phase === "answering" && (
              <span className="ml-1 inline-block h-4 w-2 animate-pulse bg-foreground align-middle" />
            )}
          </article>
        )}

        {conn === "disconnected" && (
          <p className={`rounded-lg border p-4 text-sm ${statusColors.warning.box}`}>
            로컬 에이전트에 연결되지 않았습니다. 에이전트를 실행한 뒤 다시
            시도하세요.
          </p>
        )}

        {state.error && (
          <div
            className={`flex items-center justify-between gap-3 rounded-lg p-4 text-sm ${statusColors.error.box}`}
          >
            <span>{state.error}</span>
            <button
              onClick={() => {
                saved.current = false;
                ask(
                  lastQuestion.current,
                  history.map((m) => ({
                    role: m.role,
                    content: m.content,
                  }))
                );
              }}
              className={`shrink-0 rounded-full border px-3 py-1 text-xs ${statusColors.error.button}`}
            >
              다시 시도
            </button>
          </div>
        )}
      </section>

      <SourceList sources={state.sources} />
    </main>
  );
}
