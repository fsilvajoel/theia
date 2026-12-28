"use client";

import Link from "next/link";

import { Thread } from "@/components/ui/thread";

import { api } from "@/lib/api/cliente";
import type { ChallengeCard, CompletionResult } from "@/lib/api/tipos";
import { canMarkToday } from "@/lib/desafio/periodo";
import { challengeName, markLabel } from "@/lib/desafio/textos";

import { BotaoMarcar, PANEL, TOUCH, useAction } from "./comum";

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
  const { busy, run, feedback, festa } = useAction();

  function toggle(): void {
    const on = !card.marked_today;
    const day = card.today;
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
            <span className="min-w-0">
              {challengeName(card.topic, card.owner_nickname, card.duration)}
            </span>
          </Link>
        </h3>
        <p className="text-sm text-muted-foreground">{phaseText(card)}</p>
      </div>
      {isRunning(card) ? (
        <Thread day={card.day} duration={card.duration} />
      ) : null}
      {canMarkToday(card) ? (
        <BotaoMarcar
          marked={card.marked_today}
          label={markLabel(card.topic)}
          className={TOUCH}
          busy={busy}
          onToggle={toggle}
        />
      ) : null}
      {feedback}
      {festa}
    </article>
  );
}
