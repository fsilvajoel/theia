import type { CompletionResult, Progress } from "../api/tipos";

/** Progresso com o resultado da marcação; nulo se é preciso ler de novo. */
export function withResult(
  progress: Progress | null,
  result: Partial<CompletionResult> | undefined,
): Progress | null {
  const { active_days, streak } = result ?? {};
  if (progress === null || active_days === undefined || streak === undefined) {
    return null;
  }
  return { ...progress, active_days, streak };
}
