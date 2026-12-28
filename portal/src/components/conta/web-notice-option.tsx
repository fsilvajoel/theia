"use client";

import { useCallback, useEffect, useState, type ReactNode } from "react";

import { useScreen } from "@/components/navegacao";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { api } from "@/lib/api/cliente";
import { ApiError } from "@/lib/api/erros";
import type { WebNoticeState } from "@/lib/api/tipos";
import { redirectIfExpired } from "@/lib/sessao";

type State =
  | { kind: "loading" }
  | { kind: "hidden" }
  | { kind: "offline" }
  | { kind: "ready"; on: boolean };

/** Avisos no WhatsApp das tarefas. Só aparece com a função e o número ligados. */
export function WebNoticeOption(): ReactNode {
  const screen = useScreen();
  const [state, setState] = useState<State>({ kind: "loading" });
  const [saving, setSaving] = useState(false);
  const [failed, setFailed] = useState(false);

  const load = useCallback((): void => {
    const here = screen();
    api<WebNoticeState>("/avisos-whatsapp")
      .then(({ linked, on }) => {
        if (here()) setState(linked ? { kind: "ready", on } : { kind: "hidden" });
      })
      .catch((error: unknown) => {
        if (!here() || redirectIfExpired(error)) return;
        const gone = error instanceof ApiError && error.status === 404;
        setState({ kind: gone ? "hidden" : "offline" });
      });
  }, [screen]);

  useEffect(() => {
    load();
    return () => {
      setSaving(false);
      setFailed(false);
    };
  }, [load]);

  async function turn(on: boolean): Promise<void> {
    if (saving) return;
    const here = screen();
    setSaving(true);
    setFailed(false);
    try {
      await api<void>("/avisos-whatsapp", { method: "POST", body: { on } });
      if (here()) setState({ kind: "ready", on });
    } catch (error) {
      if (!here() || redirectIfExpired(error)) return;
      // 409: o número saiu da conta nesta mesma tela.
      if (error instanceof ApiError && error.status === 409) load();
      else setFailed(true);
    }
    setSaving(false);
  }

  if (state.kind === "loading" || state.kind === "hidden") return null;

  return (
    <section
      aria-label="Avisos no WhatsApp"
      className="flex flex-col gap-2 rounded-2xl bg-card p-4 ring-1 ring-border"
    >
      {state.kind === "offline" ? (
        <div className="flex flex-wrap items-center gap-3">
          <p role="alert" className="text-sm text-destructive">
            Não deu para ver seus avisos agora.
          </p>
          <Button variant="outline" onClick={load}>
            Tentar de novo
          </Button>
        </div>
      ) : (
        <label className="flex min-h-11 items-center gap-3 font-medium">
          <Checkbox
            checked={state.on}
            aria-busy={saving}
            aria-describedby="web-notice-hint"
            onCheckedChange={(on) => void turn(on)}
          />
          Me avise no WhatsApp sobre as tarefas daqui
        </label>
      )}
      <p id="web-notice-hint" className="text-sm text-muted-foreground">
        Um resumo do que você anotar (nunca das 21h às 8h) e um lembrete no
        horário que você escolher. Vem desligado.
      </p>
      {failed && (
        <p role="alert" className="text-sm text-destructive">
          Não deu para salvar. Tente de novo.
        </p>
      )}
    </section>
  );
}
