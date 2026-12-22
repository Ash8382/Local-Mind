/**
 * Converts LLM citation markers like [1] or [1, 2] in markdown into links
 * pointing at the rendered source cards (#source-N). Fenced code blocks are
 * left untouched so code containing brackets is not corrupted.
 */
const CITATION = /\[(\d+(?:\s*,\s*\d+)*)\]/g;
const FENCE = /(```[\s\S]*?(?:```|$))/g;

export function linkifyCitations(markdown: string): string {
  return markdown
    .split(FENCE)
    .map((part, i) => {
      if (i % 2 === 1) return part; // inside a fenced code block
      return part.replace(CITATION, (_, inner: string) =>
        inner
          .split(",")
          .map((n) => `[${n.trim()}](#source-${n.trim()})`)
          .join(", ")
      );
    })
    .join("");
}
