"use client";

import { useCallback, useEffect, useState, type ReactNode } from "react";

import { SUMMARY_HINT, SummaryTime } from "@/components/conta/summary-time";
import { useScreen } from "@/components/navegacao";
import { Checkbox } from "@/components/ui/checkbox";
import { api } from "@/lib/api/cliente";
import type { SummaryState } from "@/lib/api/tipos";
import { redirectIfExpired } from "@/lib/sessao";

/** Resumo do fim do dia, na Conta. Sem ele na instalação (404), não aparece. */
export function SummaryOption(): ReactNode {
  const screen = useScreen();
  const [state, setState] = useState<SummaryState | null>(null);
  const [saving, setSaving] = useState(false);
  const [failed, setFailed] = useState(false);

  const load = useCallback((): void => {
    const here = screen();
    api<SummaryState>("/resumo")
      .then((loaded) => {
        if (here()) setState(loaded);
      })
      .catch((error: unknown) => {
        if (here()) redirectIfExpired(error);
      });
  }, [screen]);

  useEffect(() => {
    load();
    return () => {
      setSaving(false);
      setFailed(false);
    };
  }, [load]);

  async function turn(next: boolean): Promise<void> {
    if (saving) return;
    const here = screen();
    setSaving(true);
    setFailed(false);
    try {
      await api<void>("/resumo", { method: "POST", body: { on: next } });
      if (here()) setState((current) => current && { ...current, on: next });
    } catch (error) {
      if (!here() || redirectIfExpired(error)) return;
      setFailed(true);
    }
    setSaving(false);
  }

  if (state === null) return null;

  return (
    <section
      aria-label="Resumo do fim do dia"
      className="flex flex-col gap-2 rounded-2xl bg-card p-4 ring-1 ring-border"
    >
      <label className="flex min-h-11 items-center gap-3 font-medium">
        <Checkbox
          checked={state.on}
          aria-busy={saving}
          aria-describedby="summary-hint"
          onCheckedChange={(next) => void turn(next)}
        />
        Resumo do fim do dia
      </label>
      <p id="summary-hint" className="text-sm text-muted-foreground">
        {SUMMARY_HINT}
      </p>
      {state.on && (
        <SummaryTime
          time={state.time}
          onSaved={(time) => setState((current) => current && { ...current, time })}
        />
      )}
      {failed && (
        <p role="alert" className="text-sm text-destructive">
          Não deu para salvar. Tente de novo.
        </p>
      )}
    </section>
  );
}
