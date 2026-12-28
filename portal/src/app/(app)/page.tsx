"use client";

import { useEffect, useState, type ReactNode } from "react";

import { DesafiosAtivos } from "@/components/desafio/desafios-ativos";
import { ListaTarefas } from "@/components/lista-tarefas";
import { useScreen } from "@/components/navegacao";
import { Progresso } from "@/components/progresso";
import { api } from "@/lib/api/cliente";
import type { Progress } from "@/lib/api/tipos";
import { redirectIfExpired } from "@/lib/sessao";

export default function Inicio(): ReactNode {
  const screen = useScreen();
  const [progress, setProgress] = useState<Progress | null>(null);

  useEffect(() => {
    const here = screen();
    api<Progress>("/progresso")
      .then((data) => {
        if (here()) {
          setProgress(data);
        }
      })
      // Sem o número, o resto da tela continua útil.
      .catch((error: unknown) => {
        if (here()) {
          redirectIfExpired(error);
        }
      });
  }, [screen]);

  return (
    <main className="mx-auto flex w-full max-w-md flex-col gap-6 px-4 py-6">
      <h1 className="sr-only">Início</h1>
      <DesafiosAtivos />
      {progress && <Progresso progress={progress} />}
      <section aria-labelledby="today-tasks" className="flex flex-col gap-3">
        <h2 id="today-tasks" className="text-xl">
          Suas tarefas
        </h2>
        <ListaTarefas
          limit={3}
          onCompleted={(result) =>
            setProgress(
              (current) =>
                current && {
                  ...current,
                  active_days: result.active_days,
                  streak: result.streak,
                  active_today: true,
                },
            )
          }
        />
      </section>
    </main>
  );
}
