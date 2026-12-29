"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { backendClient } from "@/features/backend/backend-client";
import { statusColors } from "@/lib/status-colors";
import { useAuthStore } from "@/features/auth/auth-store";

export default function LoginPage() {
  const router = useRouter();
  const setAuth = useAuthStore((s) => s.setAuth);
  const [mode, setMode] = useState<"login" | "signup">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [name, setName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const submit = async () => {
    setLoading(true);
    setError(null);
    try {
      const res =
        mode === "signup"
          ? await backendClient.signup(email, password, name || undefined)
          : await backendClient.login(email, password);
      setAuth(res.token, res.userId, res.workspaceId);
      router.push("/search");
    } catch (e) {
      setError(
        mode === "login"
          ? "이메일 또는 비밀번호가 올바르지 않습니다."
          : e instanceof Error
            ? e.message
            : "회원가입에 실패했습니다."
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="flex flex-1 flex-col items-center justify-center gap-8 px-6">
      <Link href="/" className="text-sm font-semibold">
        LocalMind
      </Link>
      <div className="flex w-full max-w-sm flex-col gap-4">
        <h1 className="text-2xl font-bold">
          {mode === "login" ? "로그인" : "회원가입"}
        </h1>

        {mode === "signup" && (
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="이름 (선택)"
            className="rounded-lg border border-zinc-300 bg-transparent px-4 py-3 text-sm outline-none focus:border-foreground dark:border-zinc-700"
          />
        )}
        <input
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          type="email"
          placeholder="이메일"
          className="rounded-lg border border-zinc-300 bg-transparent px-4 py-3 text-sm outline-none focus:border-foreground dark:border-zinc-700"
        />
        <input
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && submit()}
          type="password"
          placeholder={mode === "signup" ? "비밀번호 (8자 이상)" : "비밀번호"}
          className="rounded-lg border border-zinc-300 bg-transparent px-4 py-3 text-sm outline-none focus:border-foreground dark:border-zinc-700"
        />

        {error && (
          <p className={`rounded-lg p-3 text-sm ${statusColors.error.box}`}>
            {error}
          </p>
        )}

        <button
          onClick={submit}
          disabled={loading || !email || !password}
          className="rounded-full bg-foreground px-4 py-3 text-sm font-medium text-background disabled:opacity-40"
        >
          {loading ? "처리 중…" : mode === "login" ? "로그인" : "가입하기"}
        </button>

        <button
          onClick={() => setMode(mode === "login" ? "signup" : "login")}
          className="text-sm text-zinc-500 hover:underline"
        >
          {mode === "login"
            ? "계정이 없나요? 회원가입"
            : "이미 계정이 있나요? 로그인"}
        </button>

        <Link
          href="/search"
          className="text-center text-xs text-zinc-400 hover:underline"
        >
          로그인 없이 계속 (로컬 단일 사용자)
        </Link>
      </div>
    </main>
  );
}
