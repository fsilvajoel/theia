"use client";

import {
  useCallback,
  useEffect,
  useLayoutEffect,
  useRef,
  useState,
  type FormEvent,
  type ReactNode,
} from "react";

import { Festa } from "@/components/festa";
import Link from "next/link";

import { useScreen } from "@/components/navegacao";
import { Button } from "@/components/ui/button";
import { EmptyState } from "@/components/ui/empty-state";
import { Input } from "@/components/ui/input";
import { Bones } from "@/components/ui/skeleton";
import { api } from "@/lib/api/cliente";
import { ApiError } from "@/lib/api/erros";
import type {
  CompletionResult,
  Task,
  TaskList,
  WebNoticeState,
} from "@/lib/api/tipos";
import { dueFrom, dueLabel, timeHint } from "@/lib/horario";
import { pointsText, rhythmNotes, WEIGHTS, type Weight } from "@/lib/ritmo";
import { redirectIfExpired } from "@/lib/sessao";
import {
  add,
  celebrate,
  createError,
  fail,
  forgetSaving,
  keepMilestone,
  load,
  reweigh,
  start,
  succeed,
  tapAllowed,
  vanish,
  visible,
  type Action,
  type Board,
  type CreateError,
  type Party,
} from "@/lib/tarefas";

/** As tarefas privadas, no Meu espaço. */
export function ListaTarefas(): ReactNode {
  const screen = useScreen();
  const [board, setBoard] = useState<Board | null>(null);
  const [loadError, setLoadError] = useState(false);
  const [party, setParty] = useState<Party | null>(null);
  const [announcement, setAnnouncement] = useState("");
  /** Pontos e avisos da última conclusão. */
  const [rhythm, setRhythm] = useState<string[]>([]);
  const listRef = useRef<HTMLDivElement>(null);
  const titleRef = useRef<HTMLHeadingElement>(null);
  /** Posição da linha que sumiu enquanto tinha o foco. */
  const focusIndex = useRef<number | null>(null);
  const removedAt = useRef<number | null>(null);

  const update = useCallback((change: (current: Board) => Board) => {
    setBoard((current) => current && change(current));
  }, []);

  const fetchList = useCallback(() => {
    const here = screen();
    api<TaskList>("/tarefas")
      .then((data) => {
        if (here()) {
          setBoard((current) => load(current, data));
          setLoadError(false);
        }
      })
      .catch((error: unknown) => {
        if (here() && !redirectIfExpired(error)) {
          setLoadError(true);
        }
      });
  }, [screen]);

  useEffect(() => {
    fetchList();
    return () => {
      update(forgetSaving);
      setParty(null);
      setRhythm([]);
      setAnnouncement("");
    };
  }, [fetchList, update]);

  useLayoutEffect(() => {
    const index = focusIndex.current;
    if (index === null) {
      return;
    }
    focusIndex.current = null;
    const next =
      listRef.current?.querySelectorAll<HTMLButtonElement>("[data-done]")[index];
    (next ?? titleRef.current)?.focus();
  });

  async function act(task: Task, action: Action, index: number): Promise<void> {
    const here = screen();
    const path = `/tarefas/${task.id}`;
    focusIndex.current = index;
    removedAt.current = performance.now();
    update((current) => start(current, task.id, action));
    setParty(keepMilestone);
    setAnnouncement("");
    try {
      if (action === "done") {
        const result = await api<CompletionResult>(`${path}/concluir`, {
          method: "POST",
        });
        if (!here()) {
          return;
        }
        setParty((current) => celebrate(current, result));
        const points = pointsText(result.points_today ?? 0);
        setRhythm([...(points ? [points] : []), ...rhythmNotes(result)]);
      } else {
        await api<void>(`${path}/descartar`, { method: "POST" });
        if (!here()) {
          return;
        }
        setAnnouncement("Tarefa descartada.");
      }
      update((current) => succeed(current, task, action));
    } catch (error) {
      if (!here() || redirectIfExpired(error)) {
        return;
      }
      // Já saiu por outro caminho.
      if (error instanceof ApiError && error.status === 404) {
        update((current) => vanish(current, task.id, action));
        return;
      }
      update((current) => fail(current, task.id, action));
    }
  }

  function tap(task: Task, action: Action, index: number): void {
    if (tapAllowed(removedAt.current, performance.now())) {
      void act(task, action, index);
    }
  }

  async function weigh(task: Task, weight: Weight): Promise<void> {
    const here = screen();
    try {
      await api<void>(`/tarefas/${task.id}/peso`, {
        method: "POST",
        body: { weight },
      });
      if (here()) {
        update((current) => reweigh(current, task.id, weight));
      }
    } catch (error) {
      if (!here() || redirectIfExpired(error)) return;
      setAnnouncement("Não deu para mudar o peso.");
      fetchList();
    }
  }

  const pending = board ? visible(board) : [];
  const loading = board === null && !loadError;

  return (
    <div ref={listRef} className="flex flex-col gap-4">
      <h2
        ref={titleRef}
        tabIndex={-1}
        className="rounded-md text-xl outline-none focus-visible:ring-3 focus-visible:ring-ring"
      >
        Para fazer
      </h2>

      <p role="status" className="sr-only">
        {loading ? "Carregando…" : announcement}
      </p>
      {loading && <Bones rows={3} />}

      <Festa
        kind={party?.celebration ?? "none"}
        activeDays={party?.active_days ?? 0}
      />

      <div role="status" className="flex flex-col gap-1 text-sm">
        {rhythm.map((note) => (
          <p key={note}>{note}</p>
        ))}
      </div>

      {board === null ? (
        loadError && (
          <div role="alert" className="flex flex-col items-start gap-2">
            <p>Não deu para carregar suas tarefas.</p>
            <Button variant="secondary" onClick={fetchList}>
              Tentar de novo
            </Button>
          </div>
        )
      ) : (
        <>
          <NewTask
            onCreated={(task) => update((current) => add(current, task))}
          />
          {content(board)}
        </>
      )}
    </div>
  );

  function content(current: Board): ReactNode {
    return (
      <>
      {pending.length === 0 ? (
        <EmptyState image>
          <p>Nada por aqui. Que tal uma coisa pequena?</p>
        </EmptyState>
      ) : (
        <ul className="flex flex-col gap-2">
          {pending.map((task, index) => {
            const row = current.rows[task.id];
            return (
              <li
                key={task.id}
                className="flex flex-col gap-2 rounded-2xl bg-card p-3 ring-1 ring-foreground/10"
              >
                <div className="flex flex-wrap items-center justify-end gap-2">
                  <p className="min-w-40 flex-1 text-base wrap-anywhere">
                    {task.text}
                    {task.due && <Due due={task.due} />}
                  </p>
                  <WeightSelect
                    label={`Peso de ${task.text}`}
                    value={task.weight ?? 3}
                    onChange={(weight) => void weigh(task, weight)}
                  />
                  <Button
                    data-done
                    onClick={() => tap(task, "done", index)}
                    aria-label={`Fiz: ${task.text}`}
                  >
                    Fiz
                  </Button>
                  <Button
                    variant="ghost"
                    className="px-2 text-muted-foreground"
                    onClick={() => tap(task, "discard", index)}
                    aria-label={`Descartar: ${task.text}`}
                  >
                    Descartar
                  </Button>
                </div>
                {row?.status === "error" && (
                  <div
                    role="alert"
                    className="flex flex-wrap items-center gap-x-2 text-sm text-destructive"
                  >
                    <span>Não deu para salvar.</span>
                    <Button
                      variant="link"
                      className="px-0 text-destructive underline"
                      onClick={() => void act(task, row.action, index)}
                    >
                      Tentar de novo
                    </Button>
                  </div>
                )}
              </li>
            );
          })}
        </ul>
      )}

      {current.done.length > 0 && (
        <section aria-labelledby="done-today" className="mt-2">
          <h2 id="done-today" className="text-lg">
            Feito hoje
          </h2>
          <ul className="mt-2 flex flex-col gap-1 text-muted-foreground">
            {current.done.map((task) => (
              <li key={task.id} className="flex gap-2 wrap-anywhere">
                <span aria-hidden>✓</span>
                <span className="min-w-0">{task.text}</span>
              </li>
            ))}
          </ul>
        </section>
      )}
      </>
    );
  }
}

function WeightSelect({
  label,
  value,
  onChange,
}: {
  label: string;
  value: Weight;
  onChange: (weight: Weight) => void;
}): ReactNode {
  return (
    <select
      aria-label={label}
      value={value}
      onChange={(event) => onChange(Number(event.target.value) as Weight)}
      className="min-h-11 rounded-lg border border-input bg-card px-2 text-sm"
    >
      {WEIGHTS.map((weight) => (
        <option key={weight.value} value={weight.value}>
          {weight.label} ({weight.value})
        </option>
      ))}
    </select>
  );
}

function Due({ due }: { due: string }): ReactNode {
  const { text, state } = dueLabel(due, new Date());
  return (
    <span
      className={`block text-sm ${state ? "font-medium text-primary" : "text-muted-foreground"}`}
    >
      {text}
      {state && ` · ${state}`}
    </span>
  );
}

/** A chave dos avisos; `null` enquanto não se sabe ou com a função desligada (404). */
function useWebNotices(): WebNoticeState | null {
  const screen = useScreen();
  const [state, setState] = useState<WebNoticeState | null>(null);

  useEffect(() => {
    const here = screen();
    api<WebNoticeState>("/avisos-whatsapp")
      .then((data) => {
        if (here()) setState(data);
      })
      .catch((error: unknown) => {
        // Sem resposta, a tarefa segue sendo anotada sem horário.
        if (here()) redirectIfExpired(error);
      });
  }, [screen]);

  return state;
}

function NewTask({
  onCreated,
}: {
  onCreated: (task: Task) => void;
}): ReactNode {
  const screen = useScreen();
  const notices = useWebNotices();
  const [time, setTime] = useState("");
  const [hint, setHint] = useState<"link" | "turn-on" | null>(null);
  const [text, setText] = useState("");
  const [weight, setWeight] = useState<Weight>(3);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<CreateError | null>(null);

  // Ao voltar à tela, o envio interrompido não pode deixar o botão preso.
  useEffect(() => () => setSending(false), []);

  async function submit(event?: FormEvent): Promise<void> {
    event?.preventDefault();
    const value = text.trim();
    if (value === "" || sending) {
      return;
    }
    const here = screen();
    setSending(true);
    setError(null);
    try {
      const task = await api<Task>("/tarefas", {
        method: "POST",
        body: {
          text: value,
          weight,
          due: notices ? dueFrom(time, new Date()) : undefined,
        },
      });
      if (here()) {
        onCreated(task);
        setText("");
        setWeight(3);
        setTime("");
        setHint(task.due && notices ? timeHint(notices) : null);
        setSending(false);
      }
    } catch (failure) {
      if (!here() || redirectIfExpired(failure)) {
        return;
      }
      // O texto fica no campo para a próxima tentativa.
      setError(createError(failure instanceof ApiError ? failure.code : ""));
      setSending(false);
    }
  }

  return (
    <form onSubmit={(event) => void submit(event)} className="flex flex-col gap-2">
      <label htmlFor="new-task" className="font-medium">
        O que você quer fazer?
      </label>
      <div className="flex gap-2">
        <Input
          id="new-task"
          value={text}
          onChange={(event) => setText(event.target.value)}
          maxLength={120}
          autoComplete="off"
          enterKeyHint="done"
        />
        <Button
          type="submit"
          className="h-12"
          disabled={sending || text.trim() === ""}
        >
          Anotar
        </Button>
      </div>
      <div className="flex items-center gap-2 text-sm text-muted-foreground">
        Peso
        <WeightSelect
          label="Peso da nova tarefa"
          value={weight}
          onChange={setWeight}
        />
      </div>
      {notices && (
        <label className="flex items-center gap-2 text-sm text-muted-foreground">
          Horário (opcional)
          <Input
            type="time"
            value={time}
            onChange={(event) => setTime(event.target.value)}
            className="w-auto"
          />
        </label>
      )}
      {hint && (
        <p role="status" className="text-sm text-muted-foreground">
          <Link href="/conta" className="text-primary underline">
            {hint === "link" ? "Ligue o WhatsApp" : "Ligue os avisos em Conta"}
          </Link>{" "}
          para ser avisado no horário.
        </p>
      )}
      {error === "invalid" && (
        <p role="alert" className="text-sm text-destructive">
          Escreva de 1 a 120 caracteres.
        </p>
      )}
      {error === "limit" && (
        <p role="alert" className="text-sm text-destructive">
          A lista está cheia. Conclua ou descarte alguma antes.
        </p>
      )}
      {error === "save" && (
        <div role="alert" className="flex flex-wrap items-center gap-x-2 text-sm text-destructive">
          <span>Não deu para salvar.</span>
          <Button
            variant="link"
            className="px-0 text-destructive underline"
            onClick={() => void submit()}
          >
            Tentar de novo
          </Button>
        </div>
      )}
    </form>
  );
}
