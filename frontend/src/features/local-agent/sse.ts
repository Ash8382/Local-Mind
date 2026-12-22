import type { SourceChunk } from "./agent-client";

export type StreamEvent =
  | { event: "status"; node: string }
  | { event: "token"; text: string }
  | { event: "sources"; sources: SourceChunk[] }
  | { event: "done" }
  | { event: "error"; message: string };

/** Parses a POST-based SSE response body into typed stream events. */
export async function* consumeSse(
  res: Response
): AsyncGenerator<StreamEvent> {
  if (!res.ok || !res.body) {
    yield { event: "error", message: `agent error ${res.status}` };
    return;
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    const parts = buffer.split("\n\n");
    buffer = parts.pop() ?? "";
    for (const part of parts) {
      const eventLine = part.match(/^event: (.+)$/m)?.[1];
      const dataLine = part.match(/^data: (.*)$/m)?.[1];
      if (!eventLine || dataLine === undefined) continue;
      const data = JSON.parse(dataLine);
      switch (eventLine) {
        case "status":
          yield { event: "status", node: data.node };
          break;
        case "token":
          yield { event: "token", text: data.text };
          break;
        case "sources":
          yield { event: "sources", sources: data };
          break;
        case "done":
          yield { event: "done" };
          return;
        case "error":
          yield { event: "error", message: data.message };
          return;
      }
    }
  }
}
