/** Textos e regras da tela "Juntos" e do que se soma ao grupo. */
import type { HomeCard } from "../api/tipos";

export function groupText(total: number, goal: number | null): string {
  if (goal !== null) return `Grupo: ${total} de ${goal} dias`;
  return `Grupo: ${total} ${total === 1 ? "dia ativo" : "dias ativos"}`;
}

/** Rótulo do botão da sessão no cartão; `null` esconde. */
export function roomLabel(
  card: Pick<HomeCard, "focusing" | "phase">,
): string | null {
  const running = card.phase === "aberto" || card.phase === "fechado";
  if (card.focusing === null || !running) return null;
  return card.focusing.some((person) => person.is_me)
    ? "Voltar à sessão"
    : "Bora junto";
}

/** Antes da resposta da API. O total do grupo é só do servidor. */
export function withCardMark(
  id: string,
  on: boolean,
): (cards: HomeCard[]) => HomeCard[] {
  return (cards) =>
    cards.map((card) =>
      card.id === id
        ? { ...card, marked_today: on, points: card.points + (on ? 1 : -1) }
        : card,
    );
}

/** `day` é o marcado. Ontem pode já ter contado por algo só da pessoa. */
export function groupGain(day: string, today: string): string {
  return day === today
    ? "Você somou 1 dia ao grupo."
    : "Seu dia de ontem conta para o grupo.";
}

export function endText(total: number | null, goal: number | null): string {
  if (total === null) return "Desafio encerrado. Vocês fizeram isso juntos.";
  const summed = `Juntos, vocês somaram ${total} dias ativos.`;
  return goal !== null && total >= goal ? `Meta batida! ${summed}` : summed;
}
