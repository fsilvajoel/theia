"use client";

import Link from "next/link";

import { Button } from "@/components/ui/button";
import { api } from "@/lib/api/cliente";
import type { ChallengeCard, CompletionResult } from "@/lib/api/tipos";
import { localDate } from "@/lib/desafio/datas";
import { challengeName, markLabel } from "@/lib/desafio/textos";

import { PANEL, TEXT_LINK, TOUCH, useAction } from "./comum";

export function phaseText(card: ChallengeCard): string {
  switch (card.phase) {
    case "aguardando":
      return "Aguardando liberação";
    case "em_breve":
      return "Começa em breve";
    case "encerrado":
      return "Encerrado";
    default:
      return `Dia ${card.day} de ${card.duration}`;
  }
}

export function isRunning(card: ChallengeCard): boolean {
  return card.phase === "aberto" || card.phase === "fechado";
}

export function Cartao({
  card,
  onMark,
}: {
  card: ChallengeCard;
  /** Atualiza a lista na hora e envia; `on` falso desfaz. */
  onMark: (
    on: boolean,
    send: () => Promise<CompletionResult>,
  ) => Promise<CompletionResult>;
}) {
  const { busy, run, feedback } = useAction();

  function toggle(): void {
    const on = !card.marked_today;
    // A lista não traz o dia do servidor: vale o do aparelho.
    const day = localDate(new Date());
    void run(() =>
      onMark(on, () =>
        api<CompletionResult>(
          `/desafios/${card.id}/${on ? "marcar" : "desmarcar"}`,
          { method: "POST", body: { day } },
        ),
      ),
    );
  }

  return (
    <article className={`${PANEL} flex flex-col gap-2`}>
      <div>
        <h3 className="text-lg leading-snug">
          <Link
            href={`/desafios/${card.id}`}
            className="flex min-h-11 items-center rounded-lg underline-offset-4 outline-none hover:underline focus-visible:ring-3 focus-visible:ring-ring/50"
          >
            {challengeName(card.topic, card.owner_nickname, card.duration)}
          </Link>
        </h3>
        <p className="text-sm text-muted-foreground">{phaseText(card)}</p>
      </div>
      {!isRunning(card) ? null : card.marked_today ? (
        <div className="flex items-center justify-between gap-3">
          <p className="font-medium text-primary">✓ Hoje está marcado</p>
          <Button
            variant="link"
            className={TEXT_LINK}
            disabled={busy}
            aria-label="Desfazer a marcação de hoje"
            onClick={toggle}
          >
            Desfazer
          </Button>
        </div>
      ) : (
        <Button className={`${TOUCH} w-full`} disabled={busy} onClick={toggle}>
          {markLabel(card.topic)}
        </Button>
      )}
      {feedback}
    </article>
  );
}
