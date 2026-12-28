"use client";

import Link from "next/link";
import { useRef, useState, useSyncExternalStore } from "react";

import { Festa } from "@/components/festa";
import { useScreen } from "@/components/navegacao";
import { Button } from "@/components/ui/button";
import type { ApiError } from "@/lib/api/erros";
import type { CompletionResult } from "@/lib/api/tipos";
import {
  canRetry,
  CLOSED_TEXTS,
  errorText,
  type StatusTexts,
} from "@/lib/desafio/avisos";
import { localDate } from "@/lib/desafio/datas";
import { groupText } from "@/lib/desafio/juntos";
import { redirectIfExpired } from "@/lib/sessao";
import { tapAllowed } from "@/lib/tarefas";

import { asApiError } from "./use-consulta";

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

export function TotalGrupo({
  total,
  goal,
  compact = false,
}: {
  total: number;
  goal: number | null;
  compact?: boolean;
}) {
  return (
    <div className="flex flex-col gap-2">
      <p
        className={`font-heading font-extrabold ${compact ? "text-lg" : "text-2xl"}`}
      >
        <span aria-hidden>🔥 </span>
        {groupText(total, goal)}
      </p>
      {goal === null ? null : (
        <progress
          aria-label="Dias ativos do grupo em relação à meta"
          value={Math.min(total, goal)}
          max={goal}
          className="h-3 w-full appearance-none overflow-hidden rounded-full [&::-moz-progress-bar]:bg-primary [&::-webkit-progress-bar]:bg-secondary [&::-webkit-progress-value]:bg-primary"
        />
      )}
    </div>
  );
}

export function Aviso({
  error,
  onRetry,
  texts,
}: {
  error: ApiError;
  onRetry?: () => void;
  texts?: StatusTexts;
}) {
  return (
    <div role="alert" className="flex flex-wrap items-center gap-x-3 gap-y-1">
      <p className="text-sm text-destructive">{errorText(error, texts)}</p>
      {CLOSED_TEXTS[error.code] ? (
        <Link href="/desafios/novo" className={TEXT_LINK}>
          Criar desafio
        </Link>
      ) : onRetry && canRetry(error) ? (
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
        Voltar para Juntos
      </Link>
    </div>
  );
}

interface Failure {
  error: ApiError;
  retry: () => void;
}

/** Envio de um toque: trava repetição, guarda o erro e mostra a festa. */
export function useAction(texts?: StatusTexts) {
  const screen = useScreen();
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState<Failure | null>(null);
  const [party, setParty] = useState<{
    result: CompletionResult;
    gain?: string;
  } | null>(null);

  /** `gain` é o que a marcação somou ao grupo, dito na comemoração. */
  async function run(
    send: () => Promise<CompletionResult | void>,
    gain?: string,
  ): Promise<void> {
    const here = screen();
    setBusy(true);
    setFailure(null);
    try {
      const result = await send();
      if (!here()) return;
      if (result && result.celebration !== "none") {
        setParty({ result, gain });
      } else {
        setParty(null);
      }
    } catch (caught) {
      if (!redirectIfExpired(caught) && here()) {
        const error = asApiError(caught);
        setFailure({ error, retry: () => void run(send, gain) });
      }
    } finally {
      setBusy(false);
    }
  }

  const feedback = failure ? (
    <Aviso error={failure.error} onRetry={failure.retry} texts={texts} />
  ) : null;
  // Quem comemora deixa a festa sempre montada, para o leitor de tela anunciar.
  const festa = (
    <Festa
      kind={party?.result.celebration ?? "none"}
      activeDays={party?.result.active_days ?? 0}
      gain={party?.gain}
    />
  );

  return { busy, run, feedback, festa };
}

/** Ignora o segundo toque de um toque duplo. */
export function useTapGuard(): (action: () => void) => void {
  const last = useRef<number | null>(null);
  return (action) => {
    const now = performance.now();
    if (!tapAllowed(last.current, now)) return;
    last.current = now;
    action();
  };
}

/**
 * Um só botão para marcar e desfazer: fica no mesmo lugar e não perde o foco.
 */
export function BotaoMarcar({
  marked,
  label,
  className,
  busy,
  onToggle,
}: {
  marked: boolean;
  label: string;
  className: string;
  busy: boolean;
  onToggle: () => void;
}) {
  const guard = useTapGuard();

  return (
    <>
      <Button
        variant={marked ? "outline" : "default"}
        className={`w-full data-disabled:opacity-50 ${className}`}
        disabled={busy}
        focusableWhenDisabled
        onClick={() => guard(onToggle)}
      >
        {marked ? "✓ Marcado hoje · Desfazer" : label}
      </Button>
      <p role="status" className="sr-only">
        {marked ? "Hoje está marcado" : ""}
      </p>
    </>
  );
}
