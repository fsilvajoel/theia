"use client";

import { useCallback, useEffect, useState, type ReactNode } from "react";

import { useScreen } from "@/components/navegacao";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { api } from "@/lib/api/cliente";
import { ApiError } from "@/lib/api/erros";
import type { NoticeState } from "@/lib/api/tipos";
import { loadLoginModes } from "@/lib/login";
import { redirectIfExpired } from "@/lib/sessao";

type State =
  | { kind: "loading" }
  | { kind: "hidden" }
  | { kind: "offline" }
  | { kind: "ready"; on: boolean };

/** "Me avise quando alguém começar", na Conta. Sem as salas (404), não aparece. */
export function NoticeOption(): ReactNode {
  const screen = useScreen();
  const [state, setState] = useState<State>({ kind: "loading" });
  const [saving, setSaving] = useState(false);
  const [failed, setFailed] = useState(false);

  const load = useCallback((): void => {
    const here = screen();
    Promise.all([api<NoticeState>("/avisos"), loadLoginModes()])
      .then(([{ on }, { email_link }]) => {
        // Sem envio de e-mail, não há aviso a oferecer.
        if (here()) {
          setState(email_link ? { kind: "ready", on } : { kind: "hidden" });
        }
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
      await api<void>("/avisos", { method: "POST", body: { on } });
      if (here()) setState({ kind: "ready", on });
    } catch (error) {
      if (!here() || redirectIfExpired(error)) return;
      setFailed(true);
    }
    setSaving(false);
  }

  if (state.kind === "loading" || state.kind === "hidden") return null;

  return (
    <section
      aria-label="Avisos"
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
            aria-describedby="notice-hint"
            onCheckedChange={(on) => void turn(on)}
          />
          Me avise quando alguém começar
        </label>
      )}
      <p id="notice-hint" className="text-sm text-muted-foreground">
        Por e-mail, no máximo 1 aviso por dia, das 9h às 21h. Vem desligado.
      </p>
      {failed && (
        <p role="alert" className="text-sm text-destructive">
          Não deu para salvar. Tente de novo.
        </p>
      )}
    </section>
  );
}
