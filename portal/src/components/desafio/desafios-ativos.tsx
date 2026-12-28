"use client";

import Link from "next/link";

import { EmptyState } from "@/components/ui/empty-state";
import { Skeleton } from "@/components/ui/skeleton";

import type { CompletionResult, HomeCard } from "@/lib/api/tipos";
import { withCardMark } from "@/lib/desafio/juntos";
import { canMarkToday } from "@/lib/desafio/periodo";
import { challengeName } from "@/lib/desafio/textos";

import { Cartao } from "./cartao";
import { Aviso, PRIMARY_LINK, TEXT_LINK } from "./comum";
import { useConsulta } from "./use-consulta";

export function DesafiosAtivos({
  onProgress,
}: {
  /** Recebe o resultado de cada marcação ou desfazer. */
  onProgress?: (result: CompletionResult) => void;
}) {
  const { data, error, reload, change } =
    useConsulta<HomeCard[]>("/desafios");

  // Com os desafios desligados a API responde 404: a seção some.
  if (error?.status === 404) return null;

  // Encerrado para quem criou ainda pode ser o último dia de quem lê.
  const isActive = (card: HomeCard): boolean =>
    card.phase !== "encerrado" || canMarkToday(card);
  const active = data?.filter(isActive) ?? [];
  const finished = data?.filter((card) => !isActive(card)) ?? [];

  return (
    <section aria-labelledby="desafios-ativos" className="flex flex-col gap-3">
      <h2 id="desafios-ativos" className="text-xl">
        Seus desafios
      </h2>
      {error ? <Aviso error={error} onRetry={() => void reload()} /> : null}
      {data === null ? (
        error ? null : (
          <Skeleton rows={1} height="h-32" />
        )
      ) : (
        <>
          {active.length === 0 ? (
            <EmptyState>
              <p className="font-heading text-lg">Aqui a gente faz junto.</p>
              <p>
                Escolha um assunto, chame o grupo por link e marque os dias em
                que aparecer. O total do grupo aparece a partir de 4 pessoas.
              </p>
              <p className="text-sm text-muted-foreground">
                Suas tarefas continuam só suas, no Meu espaço.
              </p>
            </EmptyState>
          ) : (
            <ul className="flex flex-col gap-3">
              {active.map((card) => (
                <li key={card.id}>
                  <Cartao
                    card={card}
                    onMark={async (on, send) => {
                      const result = await change(
                        {
                          apply: withCardMark(card.id, on),
                          revert: withCardMark(card.id, !on),
                        },
                        send,
                      );
                      onProgress?.(result);
                      return result;
                    }}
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
                  <Link
                    href={`/desafios/${card.id}`}
                    className={`${TEXT_LINK} max-w-full`}
                  >
                    <span className="min-w-0">
                      {challengeName(
                        card.topic,
                        card.owner_nickname,
                        card.duration,
                      )}{" "}
                      · encerrado
                    </span>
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
