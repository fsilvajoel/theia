import type { ChallengeCard } from "../api/tipos";
import { addDays } from "./datas";

/**
 * Se hoje, no fuso da pessoa, cabe no período. A fase vem do fuso de quem
 * criou e só decide quando a API não informa o início.
 */
export function canMarkToday(card: ChallengeCard): boolean {
  if (card.phase === "aguardando") return false;
  if (card.starts_on === undefined) {
    return card.phase === "aberto" || card.phase === "fechado";
  }
  // Datas `AAAA-MM-DD` se comparam como texto.
  return (
    card.starts_on <= card.today &&
    card.today <= addDays(card.starts_on, card.duration - 1)
  );
}
