import { describe, expect, it, vi, afterEach, beforeEach } from "vitest";
import { streamQuery } from "./agent-client";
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

async function collect(gen: AsyncGenerator<object>) {
  const out: object[] = [];
  for await (const ev of gen) out.push(ev);
  return out;
}

describe("streamQuery", () => {
  beforeEach(() => useAuthStore.getState().clear());
  afterEach(() => vi.unstubAllGlobals());

  it("parses status/token/sources/done events", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () =>
        sseResponse([
          'event: status\ndata: {"node":"analyze_query"}\n\n',
          'event: token\ndata: {"text":"Hello"}\n\n',
          'event: token\ndata: {"text":" world"}\n\n',
          'event: sources\ndata: [{"chunk_id":"c1","file_name":"a.md"}]\n\n',
          "event: done\ndata: {}\n\n",
        ])
      )
    );

    const events = await collect(streamQuery("ws-1", "q?"));

    expect(events).toEqual([
      { event: "status", node: "analyze_query" },
      { event: "token", text: "Hello" },
      { event: "token", text: " world" },
      { event: "sources", sources: [{ chunk_id: "c1", file_name: "a.md" }] },
      { event: "done" },
    ]);
  });

  it("handles events split across stream chunks", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () =>
        sseResponse([
          'event: token\nda',
          'ta: {"text":"ab',
          'c"}\n\nevent: done\ndata: {}\n\n',
        ])
      )
    );

    const events = await collect(streamQuery("ws-1", "q?"));
    expect(events).toEqual([
      { event: "token", text: "abc" },
      { event: "done" },
    ]);
  });

  it("sends history in the request body", async () => {
    let capturedBody = "";
    vi.stubGlobal(
      "fetch",
      vi.fn(async (_url: unknown, init?: RequestInit) => {
        capturedBody = init?.body as string;
        return sseResponse(["event: done\ndata: {}\n\n"]);
      })
    );

    await collect(
      streamQuery("ws-1", "follow-up?", [
        { role: "user", content: "first?" },
        { role: "assistant", content: "answer" },
      ])
    );

    const body = JSON.parse(capturedBody);
    expect(body.history).toHaveLength(2);
    expect(body.history[0].role).toBe("user");
    expect(body.question).toBe("follow-up?");
  });

  it("yields an error event on non-OK response", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => new Response("unauthorized", { status: 401 }))
    );

    const events = await collect(streamQuery("ws-1", "q?"));
    expect(events).toEqual([{ event: "error", message: "agent error 401" }]);
  });

  it("routes through the backend proxy with JWT when logged in", async () => {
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

    await collect(streamQuery("w-1", "q?"));

    expect(url).toBe(
      "http://localhost:8080/api/agent/proxy/api/query/stream"
    );
    expect(
      (init?.headers as Record<string, string>).Authorization
    ).toBe("Bearer jwt-123");
  });

  it("hits the agent directly with the dev token when logged out", async () => {
    let url = "";
    vi.stubGlobal(
      "fetch",
      vi.fn(async (u: unknown) => {
        url = u as string;
        return sseResponse(["event: done\ndata: {}\n\n"]);
      })
    );

    await collect(streamQuery("w-1", "q?"));

    expect(url).toBe("http://localhost:8000/api/query/stream");
  });

  it("stops on error event from the stream", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () =>
        sseResponse([
          'event: error\ndata: {"message":"llm failed"}\n\n',
          'event: token\ndata: {"text":"never"}\n\n',
        ])
      )
    );

    const events = await collect(streamQuery("ws-1", "q?"));
    expect(events).toEqual([{ event: "error", message: "llm failed" }]);
  });
});
