"use client";

import { useMemo, useState, useSyncExternalStore } from "react";

import { formatarHorario, lembretesDoDia, responder } from "@/lib/lembretes/logica";
import type { Lembrete, RespostaLembrete } from "@/lib/lembretes/tipos";

import { ListaLembretes } from "./lista-lembretes";

const FUSO = "America/Sao_Paulo" as const;

/** O dia de hoje não muda enquanto a página está aberta nesta tela inicial. */
function semMudanca(): () => void {
  return () => undefined;
}

let diaEmCache: string | null = null;

/** Dia de hoje (`AAAA-MM-DD`) em São Paulo; calculado só no cliente, com cache. */
function obterDiaHoje(): string {
  if (diaEmCache === null) {
    diaEmCache = new Intl.DateTimeFormat("en-CA", {
      timeZone: FUSO,
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
    }).format(new Date());
  }
  return diaEmCache;
}

/** No servidor (pré-renderização) ainda não há dia: evita divergência de hidratação. */
function obterDiaNoServidor(): string | null {
  return null;
}

/** Lembretes falsos do dia, pendentes, nos horários combinados. */
function criarLembretes(dia: string): Lembrete[] {
  return [
    {
      id: "exemplo-agua",
      titulo: "Beber um copo d'água",
      horario: `${dia}T09:00:00-03:00`,
      situacao: "pendente",
    },
    {
      id: "exemplo-email",
      titulo: "Responder o e-mail da escola",
      horario: `${dia}T14:00:00-03:00`,
      situacao: "pendente",
    },
    {
      id: "exemplo-roupa",
      titulo: "Separar a roupa de amanhã",
      horario: `${dia}T21:00:00-03:00`,
      situacao: "pendente",
    },
  ];
}

export function PainelLembretes() {
  const diaHoje = useSyncExternalStore(
    semMudanca,
    obterDiaHoje,
    obterDiaNoServidor,
  );
  const [alterados, setAlterados] = useState<Readonly<Record<string, Lembrete>>>(
    {},
  );

  const lembretes = useMemo<Lembrete[]>(() => {
    if (diaHoje === null) {
      return [];
    }
    const agora = new Date(`${diaHoje}T12:00:00-03:00`);
    const doDia = lembretesDoDia(criarLembretes(diaHoje), agora);
    const atualizados = doDia.map((lembrete) => alterados[lembrete.id] ?? lembrete);
    return lembretesDoDia(atualizados, agora);
  }, [diaHoje, alterados]);

  function aoResponder(id: string, resposta: RespostaLembrete): void {
    const atual = lembretes.find((lembrete) => lembrete.id === id);
    if (!atual) {
      return;
    }
    const atualizado = responder(atual, resposta);
    setAlterados((anteriores) => ({ ...anteriores, [id]: atualizado }));
  }

  if (diaHoje === null) {
    return (
      <section className="flex flex-col gap-4">
        <h2 className="text-lg font-medium text-foreground">
          Seus lembretes de hoje
        </h2>
        <p className="text-sm text-muted-foreground">
          Um instantinho. Já vou mostrar seus lembretes.
        </p>
      </section>
    );
  }

  const itens = lembretes.map((lembrete) => ({
    lembrete,
    horario: formatarHorario(lembrete.horario),
  }));

  return <ListaLembretes itens={itens} onResponder={aoResponder} />;
}
