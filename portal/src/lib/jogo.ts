/** Grade do histórico e textos da aba "Meu jogo". */
import type { Game, Milestone } from "./api/tipos";
import { addDays, shortDate } from "./desafio/datas";

/** Doze semanas, o mesmo período que a API devolve. */
export const HISTORY_DAYS = 84;

export interface DayCell {
  /** `AAAA-MM-DD`. */
  date: string;
  active: boolean;
  isToday: boolean;
}

/** 0 é domingo. */
function weekday(date: string): number {
  const [year, month, day] = date.split("-").map(Number);
  return new Date(year, month - 1, day).getDay();
}

/**
 * Semanas de domingo a sábado cobrindo os 84 dias que terminam em `today`;
 * `null` é posição fora do período.
 */
export function historyGrid(
  today: string,
  history: readonly string[],
): (DayCell | null)[][] {
  const active = new Set(history);
  const first = addDays(today, 1 - HISTORY_DAYS);
  const cells: (DayCell | null)[] = Array.from(
    { length: weekday(first) },
    () => null,
  );
  for (let offset = 0; offset < HISTORY_DAYS; offset += 1) {
    const date = addDays(first, offset);
    cells.push({ date, active: active.has(date), isToday: date === today });
  }
  while (cells.length % 7 !== 0) cells.push(null);
  return Array.from({ length: cells.length / 7 }, (_, week) =>
    cells.slice(week * 7, week * 7 + 7),
  );
}

/** O que o leitor de tela ouve em cada dia. */
export function dayLabel({ date, active, isToday }: DayCell): string {
  const day = isToday ? `Hoje, ${shortDate(date)}` : shortDate(date);
  if (active) return `${day}: dia ativo`;
  return isToday ? `${day}: ainda em aberto` : `${day}: sem registro`;
}

export function activeDaysText(count: number): string {
  return `${count} ${count === 1 ? "dia ativo" : "dias ativos"}`;
}

export function historyText(
  weeks: readonly (readonly (DayCell | null)[])[],
): string {
  const count = weeks.flat().filter((cell) => cell?.active).length;
  if (count === 0) return "Seus dias ativos aparecem aqui.";
  return `${activeDaysText(count)} neste período.`;
}

/** Uma frase sobre hoje, sem cobrar. */
export function todayText({
  active_today,
  active_days,
}: Pick<Game, "active_today" | "active_days">): string {
  if (active_today) return "Hoje já conta. Que bom ter você aqui.";
  if (active_days === 0) {
    return "Seu primeiro dia ativo começa quando você quiser.";
  }
  return "Hoje está em aberto. O que você já fez continua seu.";
}

export function milestoneText(
  { days, reached, reached_on }: Milestone,
  activeDays: number,
): string {
  if (reached) {
    if (reached_on === null) return "Conquistado";
    return `Conquistado em ${shortDate(reached_on)}/${reached_on.slice(0, 4)}`;
  }
  const left = Math.max(days - activeDays, 1);
  return `${left === 1 ? "Falta" : "Faltam"} ${activeDaysText(left)}`;
}

export function nextMilestoneText(
  next: number | null,
  activeDays: number,
): string {
  if (next === null) return "Você já passou por todos os marcos.";
  const left = milestoneText(
    { days: next, reached: false, reached_on: null },
    activeDays,
  );
  return `Próximo marco: ${activeDaysText(next)}. ${left}.`;
}
