import { describe, expect, it, vi, afterEach, beforeEach } from "vitest";
import { streamQueryViaBackend } from "./backend-client";
import { useAuthStore } from "@/features/auth/auth-store";

function sseResponse(chunks: string[]): Response {
  const encoder = new TextEncoder();
  const stream = new ReadableStream<Uint8Array>({
    start(controller) {
      for (const c of chunks) controller.enqueue(encoder.encode(c));
      controller.close();
    },
  });
  return new Response(stream, { status: 200 });
}

describe("streamQueryViaBackend", () => {
  beforeEach(() => {
    useAuthStore.getState().clear();
  });
  afterEach(() => vi.unstubAllGlobals());

  it("posts to the backend proxy with the JWT bearer token", async () => {
    useAuthStore.getState().setAuth("jwt-123", "u-1", "w-1");
    let url = "";
    let init: RequestInit | undefined;
    vi.stubGlobal(
      "fetch",
      vi.fn(async (u: unknown, i?: RequestInit) => {
        url = u as string;
        init = i;
        return sseResponse(["event: done\ndata: {}\n\n"]);
      })
    );

    const events = [];
    for await (const ev of streamQueryViaBackend("w-1", "q?")) {
      events.push(ev);
    }

    expect(url).toBe("http://localhost:8080/api/agent/query/stream");
    expect((init?.headers as Record<string, string>).Authorization).toBe(
      "Bearer jwt-123"
    );
    expect(JSON.parse(init?.body as string)).toMatchObject({
      workspaceId: "w-1",
      question: "q?",
      history: [],
    });
    expect(events).toEqual([{ event: "done" }]);
  });

  it("parses proxied SSE events identically to the direct client", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () =>
        sseResponse([
          'event: status\ndata: {"node":"rerank"}\n\n',
          'event: token\ndata: {"text":"a"}\n\n',
          "event: done\ndata: {}\n\n",
        ])
      )
    );

    const events = [];
    for await (const ev of streamQueryViaBackend("w-1", "q?")) {
      events.push(ev);
    }
    expect(events).toEqual([
      { event: "status", node: "rerank" },
      { event: "token", text: "a" },
      { event: "done" },
    ]);
  });
});
