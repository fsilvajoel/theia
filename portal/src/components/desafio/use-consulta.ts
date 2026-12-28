"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { useScreen } from "@/components/navegacao";
import { api } from "@/lib/api/cliente";
import { ApiError } from "@/lib/api/erros";
import { startPolling } from "@/lib/desafio/atualizacao";
import { redirectIfExpired } from "@/lib/sessao";

const EVERY_MS = 15_000;

export function asApiError(error: unknown): ApiError {
  return error instanceof ApiError
    ? error
    : new ApiError(0, "erro_inesperado");
}

interface Change<T> {
  apply: (data: T) => T;
  revert: (data: T) => T;
}

/** Lê `path` a cada 15 segundos e aplica mudanças antes da resposta da API. */
export function useConsulta<T>(path: string) {
  const screen = useScreen();
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  // `startPolling` não cancela a chamada em voo: a resposta velha é ignorada.
  const version = useRef(0);
  const writing = useRef(0);

  const load = useCallback(async (): Promise<void> => {
    const startedAt = ++version.current;
    const here = screen();
    const stale = (): boolean =>
      !here() || startedAt !== version.current || writing.current > 0;
    try {
      const fresh = await api<T>(path);
      if (stale()) return;
      setData(fresh);
      setError(null);
    } catch (caught) {
      if (stale()) return;
      const problem = asApiError(caught);
      if (redirectIfExpired(problem)) return;
      if (problem.status === 404) setData(null);
      setError(problem);
    }
  }, [path, screen]);

  useEffect(() => startPolling(load, EVERY_MS), [load]);

  /** Aplica a mudança, envia e volta atrás se a API recusar. */
  const change = useCallback(
    async <R>(
      { apply, revert }: Change<T>,
      send: () => Promise<R>,
    ): Promise<R> => {
      version.current += 1;
      writing.current += 1;
      setData((current) => (current === null ? null : apply(current)));
      try {
        return await send();
      } catch (caught) {
        setData((current) => (current === null ? null : revert(current)));
        throw asApiError(caught);
      } finally {
        writing.current -= 1;
        void load();
      }
    },
    [load],
  );

  return { data, error, reload: load, change };
}
