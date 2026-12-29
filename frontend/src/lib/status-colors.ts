/**
 * Shared semantic status colors. Pages and features must not hardcode
 * palette classes — adjust tones here instead.
 */
export const statusColors = {
  success: {
    badge: "bg-green-500/10 text-green-600 dark:text-green-400",
    dot: "bg-green-500",
    box: "border-green-500/40 bg-green-500/5",
  },
  error: {
    badge: "bg-red-500/10 text-red-600 dark:text-red-400",
    dot: "bg-red-500",
    box: "bg-red-500/10 text-red-600 dark:text-red-400",
    text: "text-red-500",
    hoverText: "hover:text-red-500",
    button: "border-red-500/40 hover:bg-red-500/10",
  },
  warning: {
    badge: "bg-amber-500/10 text-amber-600 dark:text-amber-400",
    dot: "bg-yellow-500",
    box: "border-amber-500/30 bg-amber-500/10 text-amber-600 dark:text-amber-400",
  },
  neutral: {
    badge: "bg-zinc-500/10 text-zinc-500",
  },
} as const;

export type StatusTone = keyof typeof statusColors;

const SUCCESS_STATUSES = new Set(["indexed", "completed", "connected"]);
const ERROR_STATUSES = new Set(["failed", "removed"]);
const WARNING_STATUSES = new Set(["pending", "running", "connecting"]);

/** Map a domain status string to a badge color class. */
export function statusBadge(status: string): string {
  if (SUCCESS_STATUSES.has(status)) return statusColors.success.badge;
  if (ERROR_STATUSES.has(status)) return statusColors.error.badge;
  if (WARNING_STATUSES.has(status)) return statusColors.warning.badge;
  return statusColors.neutral.badge;
}
