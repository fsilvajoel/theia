"use client";

import { ChevronRight, Lock } from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useState, type ReactNode } from "react";

import { InstallCard } from "@/components/app-install/install-card";
import { PANEL } from "@/components/desafio/comum";
import { DesafiosAtivos } from "@/components/desafio/desafios-ativos";
import { useScreen } from "@/components/navegacao";
import { Progresso } from "@/components/progresso";
import { COLUMN, COLUMNS, PAGE_WIDE, PageHeader } from "@/components/ui/layout";
import { api } from "@/lib/api/cliente";
import type { CompletionResult, Progress } from "@/lib/api/tipos";
import { withResult } from "@/lib/desafio/progresso";
import { redirectIfExpired } from "@/lib/sessao";

export default function Juntos(): ReactNode {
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
    <main className={PAGE_WIDE}>
      <PageHeader title="Juntos" />
      <div className={COLUMNS}>
        <div className={COLUMN}>
          <DesafiosAtivos onProgress={marked} />
        </div>
        <div className={COLUMN}>
          {progress && <Progresso progress={progress} />}
          <Link
            href="/espaco"
            className={`${PANEL} flex min-h-14 items-center gap-3 outline-none hover:bg-secondary focus-visible:ring-3 focus-visible:ring-ring`}
          >
            <Lock aria-hidden className="size-5 shrink-0" />
            <span className="min-w-0 flex-1">
              <span className="block font-medium">Meu espaço</span>
              <span className="block text-sm text-muted-foreground">
                Suas tarefas, só você vê.
              </span>
            </span>
            <ChevronRight aria-hidden className="size-5 shrink-0" />
          </Link>
        </div>
      </div>
      <InstallCard />
    </main>
  );
}
