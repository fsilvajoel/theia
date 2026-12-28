"use client";

import Link from "next/link";
import type { ReactNode } from "react";

import { PANEL, PRIMARY_LINK } from "@/components/desafio/comum";
import { useConsulta } from "@/components/desafio/use-consulta";
import type { RoomView } from "@/lib/api/tipos";
import { entryState, type EntryState } from "@/lib/sala/room";

import { Presence } from "./presence";

const LABELS: Readonly<Record<Exclude<EntryState, "hidden">, string>> = {
  start: "Bora junto",
  join: "Bora junto",
  back: "Voltar à sessão",
  answer: "Responder sobre a sessão",
};

/** O "Bora junto" da tela do desafio. Sem sala (404), não aparece. */
export function RoomEntry({ challengeId }: { challengeId: string }): ReactNode {
  const { data } = useConsulta<RoomView>(`/desafios/${challengeId}/sala`);
  if (data === null) return null;
  const state = entryState(data);
  if (state === "hidden") return null;

  return (
    <section
      aria-label="Sessão de 25 minutos"
      className={`${PANEL} flex flex-col gap-3`}
    >
      {data.room ? (
        <Presence people={data.room.people} topic={data.topic} />
      ) : (
        <p className="text-sm text-muted-foreground">
          {state === "answer"
            ? "Sua última sessão terminou."
            : "25 minutos de foco, junto com o grupo."}
        </p>
      )}
      <Link href={`/desafios/${challengeId}/sala`} className={PRIMARY_LINK}>
        {LABELS[state]}
      </Link>
    </section>
  );
}
