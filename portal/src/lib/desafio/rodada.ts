import type { ChallengeCard } from "../api/tipos";

export type NextRound = "carregando" | "ver" | "entrar";

/**
 * A lista de desafios diz se a pessoa já está na próxima rodada, inclusive quem
 * herdou o desafio encerrado. Sem a lista, "entrar" serve aos dois casos.
 */
export function nextRound(
  nextId: string,
  mine: readonly ChallengeCard[] | null,
  unavailable: boolean,
): NextRound {
  if (mine?.some((card) => card.id === nextId)) return "ver";
  return mine === null && !unavailable ? "carregando" : "entrar";
}
