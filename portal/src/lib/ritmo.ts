/** Peso, pontos do dia e avisos da sequência. Tudo só da própria pessoa. */

export type Weight = 1 | 3 | 5;

export const WEIGHTS: readonly { value: Weight; label: string }[] = [
  { value: 1, label: "leve" },
  { value: 3, label: "média" },
  { value: 5, label: "crítica" },
];

export function pointsText(points: number): string | null {
  if (points === 0) return null;
  return `Hoje: ${points} ${points === 1 ? "ponto" : "pontos"}.`;
}

export const GOAL_MIN = 3;
export const GOAL_MAX = 1000;

export function goalText(points: number, goal: number): string {
  if (points >= goal) {
    return `Meta de hoje feita! Pontos: ${points}, meta: ${goal}.`;
  }
  return `Meta de hoje: ${points} de ${goal} pontos.`;
}

/** O que foi digitado no campo, ou `null` se não serve como meta. */
export function parseGoal(value: string): number | null {
  const goal = Number(value.trim());
  return Number.isInteger(goal) && goal >= GOAL_MIN && goal <= GOAL_MAX
    ? goal
    : null;
}

export interface Rhythm {
  streak?: number;
  joker_held?: boolean;
  rescued?: boolean;
  rescuable?: number;
}

export function rhythmNotes({
  streak,
  joker_held,
  rescued,
  rescuable,
}: Rhythm): string[] {
  const notes: string[] = [];
  if (joker_held) notes.push("Seu coringa da semana segurou seus dias seguidos ontem.");
  if (rescued) {
    notes.push(`Você usou o resgate: seus dias seguidos voltaram. Dias seguidos: ${streak}.`);
  }
  if (rescuable) {
    notes.push(
      `Uma tarefa de peso 3 ou mais hoje traz seus ${rescuable} dias de volta.`,
    );
  }
  return notes;
}
