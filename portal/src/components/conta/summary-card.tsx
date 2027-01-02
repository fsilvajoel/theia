"use client";

import { useEffect, useState, type ReactNode } from "react";

import { SUMMARY_HINT, SummaryTime } from "@/components/conta/summary-time";
import { PANEL } from "@/components/desafio/comum";
import { useScreen } from "@/components/navegacao";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api/cliente";
import type { SummaryState } from "@/lib/api/tipos";
import { redirectIfExpired } from "@/lib/sessao";

/**
 * A pergunta sobre o resumo, uma única vez entre todos os canais. Só conta como
 * perguntada quando o cartão aparece na tela.
 */
export function SummaryCard(): ReactNode {
  const screen = useScreen();
  const [time, setTime] = useState<string | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    const here = screen();
    api<SummaryState>("/resumo")
      .then(async (state) => {
        if (!here() || !state.on || state.asked) return;
        setTime(state.time);
        await api<void>("/resumo", { method: "POST", body: { asked: true } });
      })
      .catch((error: unknown) => {
        // Sem a função (404) ou sem rede, o cartão fica para outra vez.
        if (here()) redirectIfExpired(error);
      });
  }, [screen]);

  async function refuse(): Promise<void> {
    const here = screen();
    setFailed(false);
    try {
      await api<void>("/resumo", { method: "POST", body: { on: false } });
      if (here()) setTime(null);
    } catch (error) {
      if (!here() || redirectIfExpired(error)) return;
      setFailed(true);
    }
  }

  if (time === null) return null;

  return (
    <section aria-label="Resumo do fim do dia" className={`${PANEL} flex flex-col gap-2`}>
      <h2 className="font-medium">Resumo do fim do dia</h2>
      <p className="text-sm text-muted-foreground">{SUMMARY_HINT}</p>
      <SummaryTime time={time} onSaved={setTime} />
      <Button variant="ghost" className="self-start" onClick={() => void refuse()}>
        Não quero receber
      </Button>
      {failed && (
        <p role="alert" className="text-sm text-destructive">
          Não deu para salvar. Tente de novo.
        </p>
      )}
    </section>
  );
}
