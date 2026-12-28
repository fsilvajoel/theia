"use client";

import { useCallback, useEffect, useState, type ReactNode } from "react";

import { DesafiosAtivos } from "@/components/desafio/desafios-ativos";
import { ListaTarefas } from "@/components/lista-tarefas";
import { useScreen } from "@/components/navegacao";
import { Progresso } from "@/components/progresso";
import { api } from "@/lib/api/cliente";
import type { CompletionResult, Progress } from "@/lib/api/tipos";
import { withResult } from "@/lib/desafio/progresso";
import { redirectIfExpired } from "@/lib/sessao";

export default function Inicio(): ReactNode {
  const screen = useScreen();
  const [progress, setProgress] = useState<Progress | null>(null);

  const loadProgress = useCallback(() => {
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

  useEffect(loadProgress, [loadProgress]);

  function marked(result: CompletionResult): void {
    const next = withResult(progress, result);
    if (next === null) {
      loadProgress();
    } else {
      setProgress(next);
    }
  }

  return (
    <main className="mx-auto flex w-full max-w-md flex-col gap-6 px-4 py-6">
      <h1 className="sr-only">Início</h1>
      <DesafiosAtivos onProgress={marked} />
      {progress && <Progresso progress={progress} />}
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
    </main>
  );
}
