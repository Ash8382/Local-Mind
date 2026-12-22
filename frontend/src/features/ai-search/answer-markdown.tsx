"use client";

import ReactMarkdown from "react-markdown";
import { linkifyCitations } from "./citations";

function scrollToSource(href: string) {
  const el = document.getElementById(href.slice(1));
  if (!el) return;
  el.scrollIntoView({ behavior: "smooth", block: "center" });
  el.classList.add("ring-2", "ring-foreground/50");
  setTimeout(() => el.classList.remove("ring-2", "ring-foreground/50"), 1200);
}

/** Renders an answer as markdown; [n] citations become jump links to source cards. */
export function AnswerMarkdown({ content }: { content: string }) {
  return (
    <div className="answer-md text-sm leading-7">
      <ReactMarkdown
        components={{
          a: ({ href, children }) =>
            href?.startsWith("#source-") ? (
              <button
                onClick={(e) => {
                  e.preventDefault();
                  scrollToSource(href);
                }}
                className="mx-0.5 inline-flex h-5 min-w-5 items-center justify-center rounded-full bg-foreground/10 px-1 align-middle text-xs font-medium hover:bg-foreground/20"
              >
                {children}
              </button>
            ) : (
              <a
                href={href}
                target="_blank"
                rel="noreferrer"
                className="underline"
              >
                {children}
              </a>
            ),
          p: ({ children }) => <p className="my-2">{children}</p>,
          ul: ({ children }) => (
            <ul className="my-2 list-disc pl-5">{children}</ul>
          ),
          ol: ({ children }) => (
            <ol className="my-2 list-decimal pl-5">{children}</ol>
          ),
          code: ({ children }) => (
            <code className="rounded bg-zinc-100 px-1 py-0.5 font-mono text-[0.85em] dark:bg-zinc-800">
              {children}
            </code>
          ),
          pre: ({ children }) => (
            <pre className="my-3 overflow-x-auto rounded-lg bg-zinc-100 p-3 text-xs dark:bg-zinc-800">
              {children}
            </pre>
          ),
        }}
      >
        {linkifyCitations(content)}
      </ReactMarkdown>
    </div>
  );
}
