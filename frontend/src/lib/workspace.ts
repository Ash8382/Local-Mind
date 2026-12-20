// MVP: single-user mode uses one fixed workspace id.
// Multi-user auth lands via the Spring Boot backend later.
export const DEFAULT_WORKSPACE_ID =
  process.env.NEXT_PUBLIC_WORKSPACE_ID ??
  "00000000-0000-0000-0000-000000000001";
