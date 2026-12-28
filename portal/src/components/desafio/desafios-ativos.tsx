"use client";

import Link from "next/link";

import type { ChallengeCard } from "@/lib/api/tipos";
import { challengeName } from "@/lib/desafio/textos";

import { Cartao } from "./cartao";
import { Aviso, PRIMARY_LINK, TEXT_LINK } from "./comum";
import { useConsulta } from "./use-consulta";

function setMarked(
  id: string,
  on: boolean,
): (cards: ChallengeCard[]) => ChallengeCard[] {
  return (cards) =>
    cards.map((card) =>
      card.id === id ? { ...card, marked_today: on } : card,
    );
}

export function DesafiosAtivos() {
  const { data, error, reload, change } =
    useConsulta<ChallengeCard[]>("/desafios");

  // Com os desafios desligados a API responde 404: a seção some.
  if (error?.status === 404) return null;

  const active = data?.filter((card) => card.phase !== "encerrado") ?? [];
  const finished = data?.filter((card) => card.phase === "encerrado") ?? [];

  return (
    <section aria-labelledby="desafios-ativos" className="flex flex-col gap-3">
      <h2 id="desafios-ativos" className="text-xl">
        Seus desafios
      </h2>
      {error ? <Aviso error={error} onRetry={() => void reload()} /> : null}
      {data === null ? (
        error ? null : (
          <p className="text-muted-foreground">Carregando…</p>
        )
      ) : (
        <>
          {active.length === 0 ? (
            <p className="text-muted-foreground">
              Escolha um assunto, chame sua turma e façam juntos.
            </p>
          ) : (
            <ul className="flex flex-col gap-3">
              {active.map((card) => (
                <li key={card.id}>
                  <Cartao
                    card={card}
                    onMark={(on, send) =>
                      change(
                        {
                          apply: setMarked(card.id, on),
                          revert: setMarked(card.id, !on),
                        },
                        send,
                      )
                    }
                  />
                </li>
              ))}
            </ul>
          )}
          <Link href="/desafios/novo" className={PRIMARY_LINK}>
            Criar desafio
          </Link>
          {finished.length > 0 ? (
            <ul aria-label="Desafios encerrados">
              {finished.map((card) => (
                <li key={card.id}>
                  <Link href={`/desafios/${card.id}`} className={TEXT_LINK}>
                    {challengeName(
                      card.topic,
                      card.owner_nickname,
                      card.duration,
                    )}{" "}
                    · encerrado
                  </Link>
                </li>
              ))}
            </ul>
          ) : null}
        </>
      )}
    </section>
  );
}
