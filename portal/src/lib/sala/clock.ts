/** Relógio de 25 minutos. Nada aqui lê a hora do aparelho. */

export const SESSION_MINUTES = 25;

const MINUTE_MS = 60_000;

/**
 * Quanto falta: `ends_at` menos a hora do servidor, descontado o tempo passado
 * desde que a resposta chegou (medido por um relógio que só anda para a frente).
 */
export function remainingMs(
  endsAt: string,
  serverNow: string,
  elapsedMs: number,
): number {
  return Math.max(0, Date.parse(endsAt) - Date.parse(serverNow) - elapsedMs);
}

/** `MM:SS`, arredondando para cima: "00:00" só quando acabou. */
export function formatRemaining(leftMs: number): string {
  const seconds = Math.ceil(leftMs / 1000);
  const pad = (value: number): string => String(value).padStart(2, "0");
  return `${pad(Math.floor(seconds / 60))}:${pad(seconds % 60)}`;
}

/** Nós já passados, de 0 a 25. O nó seguinte é o minuto corrente. */
export function minuteKnot(leftMs: number): number {
  const passed = Math.floor(SESSION_MINUTES - leftMs / MINUTE_MS);
  return Math.min(SESSION_MINUTES, Math.max(0, passed));
}

/** Para o leitor de tela: muda poucas vezes, nunca a cada segundo. */
export function clockAnnouncement(leftMs: number): string {
  if (leftMs <= 0) return "O tempo acabou.";
  if (leftMs <= MINUTE_MS) return "Falta 1 minuto ou menos.";
  if (leftMs <= 5 * MINUTE_MS) return "Faltam 5 minutos ou menos.";
  return "";
}
