"use client";

import Link from "next/link";
import { useState, useSyncExternalStore } from "react";

import { Festa } from "@/components/festa";
import { useScreen } from "@/components/navegacao";
import { Button } from "@/components/ui/button";
import type { ApiError } from "@/lib/api/erros";
import type { CompletionResult } from "@/lib/api/tipos";
import { localDate } from "@/lib/desafio/datas";
import { redirectIfExpired } from "@/lib/sessao";

import { asApiError } from "./use-consulta";

export const PAGE = "mx-auto flex w-full max-w-md flex-col gap-4 px-4 py-6";
export const TOUCH = "min-h-11 px-4 text-base";
export const PANEL = "rounded-2xl bg-card p-4 ring-1 ring-border";
export const TEXT_LINK =
  "inline-flex min-h-11 items-center rounded-lg px-0 text-base font-medium text-primary underline underline-offset-4 outline-none focus-visible:ring-3 focus-visible:ring-ring/50";
export const PRIMARY_LINK =
  "inline-flex min-h-11 items-center justify-center rounded-lg bg-primary px-4 text-base font-medium text-primary-foreground outline-none hover:bg-primary/90 focus-visible:ring-3 focus-visible:ring-ring/50";

function subscribeNothing(): () => void {
  return () => {};
}

/** Hoje no aparelho; vazio no HTML gerado no build. */
export function useToday(): string {
  return useSyncExternalStore(
    subscribeNothing,
    () => localDate(new Date()),
    () => "",
  );
}

export const CLOSED_TEXTS: Readonly<Record<string, string>> = {
  lotado: "Esse grupo já está completo. Que tal criar o seu?",
  entrada_encerrada:
    "A entrada desse desafio já fechou. Que tal criar o seu?",
};

export function errorText(error: ApiError): string {
  if (error.code === "sem_conexao") return "Sem conexão agora.";
  if (error.code === "dia_invalido") return "Esse dia já não pode ser marcado.";
  const closed = CLOSED_TEXTS[error.code];
  if (closed) return closed;
  if (error.status === 404) return "Isso não está mais disponível.";
  if (error.status === 429) return "Muitos toques seguidos. Espere um pouco.";
  return "Não deu certo agora.";
}

export function Aviso({
  error,
  onRetry,
}: {
  error: ApiError;
  onRetry?: () => void;
}) {
  return (
    <div role="alert" className="flex flex-wrap items-center gap-x-3 gap-y-1">
      <p className="text-sm text-destructive">{errorText(error)}</p>
      {CLOSED_TEXTS[error.code] ? (
        <Link href="/desafios/novo" className={TEXT_LINK}>
          Criar desafio
        </Link>
      ) : onRetry && error.code !== "dia_invalido" && error.status !== 404 ? (
        <Button variant="outline" className={TOUCH} onClick={onRetry}>
          Tentar de novo
        </Button>
      ) : null}
    </div>
  );
}

export function NaoEncontrado() {
  return (
    <div className="flex flex-col items-start gap-2">
      <h1 className="text-2xl">Desafio não encontrado</h1>
      <p className="text-muted-foreground">
        Para entrar em um grupo, peça o link do convite a quem criou o desafio.
      </p>
      <Link href="/" className={TEXT_LINK}>
        Voltar ao Início
      </Link>
    </div>
  );
}

interface Failure {
  error: ApiError;
  retry: () => void;
}

/** Envio de um toque: trava repetição, guarda o erro e mostra a festa. */
export function useAction() {
  const screen = useScreen();
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState<Failure | null>(null);
  const [party, setParty] = useState<CompletionResult | null>(null);

  async function run(
    send: () => Promise<CompletionResult | void>,
  ): Promise<void> {
    const here = screen();
    setBusy(true);
    setFailure(null);
    try {
      const result = await send();
      if (!here()) return;
      if (result && result.celebration !== "none") {
        setParty(result);
      } else {
        setParty(null);
      }
    } catch (caught) {
      if (!redirectIfExpired(caught) && here()) {
        const error = asApiError(caught);
        setFailure({ error, retry: () => void run(send) });
      }
    } finally {
      setBusy(false);
    }
  }

  const feedback = failure ? (
    <Aviso error={failure.error} onRetry={failure.retry} />
  ) : null;
  // Quem comemora deixa a festa sempre montada, para o leitor de tela anunciar.
  const festa = (
    <Festa
      kind={party?.celebration ?? "none"}
      activeDays={party?.active_days ?? 0}
    />
  );

  return { busy, run, feedback, festa };
}
