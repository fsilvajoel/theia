"use client";

import {
  useCallback,
  useEffect,
  useState,
  type FormEvent,
  type ReactNode,
} from "react";

import { useScreen } from "@/components/navegacao";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { api } from "@/lib/api/cliente";
import { GOAL_MAX, GOAL_MIN, goalText, parseGoal } from "@/lib/ritmo";
import { redirectIfExpired } from "@/lib/sessao";

/** Meta de pontos por dia, só de quem está lendo. Desligada (404), não aparece. */
export function DailyGoal({ points }: { points: number }): ReactNode {
  const screen = useScreen();
  const [state, setState] = useState<{ goal: number | null } | null>(null);
  const [draft, setDraft] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback((): void => {
    const here = screen();
    api<{ goal: number | null }>("/meta")
      .then((found) => {
        if (!here()) return;
        setState(found);
        setDraft(found.goal?.toString() ?? "");
      })
      .catch((failure: unknown) => {
        if (here()) redirectIfExpired(failure);
      });
  }, [screen]);

  useEffect(() => {
    load();
    return () => {
      setSaving(false);
      setError(null);
    };
  }, [load]);

  async function save(goal: number | null): Promise<void> {
    if (saving) return;
    const here = screen();
    setSaving(true);
    setError(null);
    try {
      await api<void>("/meta", { method: "POST", body: { goal } });
      if (here()) {
        setState({ goal });
        setDraft(goal?.toString() ?? "");
      }
    } catch (failure) {
      if (!here() || redirectIfExpired(failure)) return;
      setError("Não deu para salvar. Tente de novo.");
    }
    setSaving(false);
  }

  function submit(event: FormEvent<HTMLFormElement>): void {
    event.preventDefault();
    const goal = parseGoal(draft);
    if (goal === null) {
      setError(`Escolha um número de ${GOAL_MIN} a ${GOAL_MAX}.`);
      return;
    }
    void save(goal);
  }

  if (state === null) return null;

  return (
    <section
      aria-label="Meta diária"
      className="flex flex-col gap-2 rounded-2xl bg-card p-4 ring-1 ring-border"
    >
      <p role="status" className="font-medium">
        {state.goal === null
          ? "Meta diária: opcional. Um bom começo é 5 pontos."
          : goalText(points, state.goal)}
      </p>
      <form onSubmit={submit} noValidate className="flex flex-col gap-2">
        <label htmlFor="daily-goal" className="text-sm text-muted-foreground">
          Pontos por dia (só você vê)
        </label>
        <div className="flex flex-wrap gap-2">
          <Input
            // Com a fonte grande, o botão desce em vez de esmagar o número.
            className="min-w-28 flex-1"
            id="daily-goal"
            type="number"
            inputMode="numeric"
            min={GOAL_MIN}
            max={GOAL_MAX}
            value={draft}
            aria-describedby={error ? "daily-goal-error" : undefined}
            aria-invalid={error ? true : undefined}
            onChange={(event) => setDraft(event.target.value)}
          />
          <Button type="submit" variant="outline" className="min-h-12" disabled={saving}>
            Salvar
          </Button>
        </div>
      </form>
      {state.goal !== null && (
        <Button
          variant="ghost"
          className="self-start"
          disabled={saving}
          onClick={() => void save(null)}
        >
          Tirar meta
        </Button>
      )}
      {error && (
        <p id="daily-goal-error" role="alert" className="text-sm text-destructive">
          {error}
        </p>
      )}
    </section>
  );
}
