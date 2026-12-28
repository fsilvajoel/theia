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
  if (joker_held) notes.push("Seu coringa da semana segurou a sequência ontem.");
  if (rescued) {
    notes.push(`Você usou o resgate: sua sequência voltou, com ${streak} dias.`);
  }
  if (rescuable) {
    notes.push(
      `Uma tarefa de peso 3 ou mais hoje traz seus ${rescuable} dias de volta.`,
    );
  }
  return notes;
}
