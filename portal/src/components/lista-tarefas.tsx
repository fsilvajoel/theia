"use client";

import Image from "next/image";
import Link from "next/link";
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
import { useScreen } from "@/components/navegacao";
import { Button, buttonVariants } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { api } from "@/lib/api/cliente";
import { ApiError } from "@/lib/api/erros";
import type { CompletionResult, Task, TaskList } from "@/lib/api/tipos";
import { redirectIfExpired } from "@/lib/sessao";
import {
  add,
  celebrate,
  createError,
  fail,
  forgetSaving,
  keepMilestone,
  load,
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

interface Props {
  /** No Início: poucas tarefas, só "Fiz". Sem limite: o Meu espaço completo. */
  limit?: number;
  onCompleted?: (result: CompletionResult) => void;
}

export function ListaTarefas({ limit, onCompleted }: Props): ReactNode {
  const full = limit === undefined;
  const screen = useScreen();
  const [board, setBoard] = useState<Board | null>(null);
  const [loadError, setLoadError] = useState(false);
  const [party, setParty] = useState<Party | null>(null);
  const [announcement, setAnnouncement] = useState("");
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
        onCompleted?.(result);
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

  const pending = board ? visible(board) : [];
  const shown = pending.slice(0, limit);
  const loading = board === null && !loadError;

  return (
    <div ref={listRef} className="flex flex-col gap-4">
      <h2
        ref={titleRef}
        tabIndex={-1}
        className="rounded-md text-xl outline-none focus-visible:ring-3 focus-visible:ring-ring"
      >
        {full ? "Para fazer" : "Suas tarefas"}
      </h2>

      <p
        role="status"
        className={loading ? "text-muted-foreground" : "sr-only"}
      >
        {loading ? "Carregando…" : announcement}
      </p>

      <Festa
        kind={party?.celebration ?? "none"}
        activeDays={party?.active_days ?? 0}
      />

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
          {full && (
            <NewTask
              onCreated={(task) => update((current) => add(current, task))}
            />
          )}
          {content(board)}
        </>
      )}
    </div>
  );

  function content(current: Board): ReactNode {
    return (
      <>
      {shown.length === 0 ? (
        <div className="flex flex-col items-center gap-3 rounded-2xl border border-dashed border-muted-foreground/50 p-6 text-center">
          <Image
            src="/tehia-acolhendo.svg"
            alt=""
            width={96}
            height={96}
            className="size-24"
          />
          <p>Nada por aqui. Que tal uma coisa pequena?</p>
          {!full && (
            <Link
              href="/espaco"
              className={buttonVariants({ variant: "secondary" })}
            >
              Anotar no Meu espaço
            </Link>
          )}
        </div>
      ) : (
        <ul className="flex flex-col gap-2">
          {shown.map((task, index) => {
            const row = current.rows[task.id];
            return (
              <li
                key={task.id}
                className="flex flex-col gap-2 rounded-2xl bg-card p-3 ring-1 ring-foreground/10"
              >
                <div className="flex items-center gap-3">
                  <p className="min-w-0 flex-1 text-base wrap-anywhere">
                    {task.text}
                  </p>
                  <Button
                    data-done
                    onClick={() => tap(task, "done", index)}
                    aria-label={`Fiz: ${task.text}`}
                  >
                    Fiz
                  </Button>
                  {full && (
                    <Button
                      variant="ghost"
                      className="px-2 text-muted-foreground"
                      onClick={() => tap(task, "discard", index)}
                      aria-label={`Descartar: ${task.text}`}
                    >
                      Descartar
                    </Button>
                  )}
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

      {!full && pending.length > 0 && (
        <Link
          href="/espaco"
          className={buttonVariants({ variant: "link", className: "self-start px-0" })}
        >
          Ver tudo no Meu espaço
        </Link>
      )}

      {full && current.done.length > 0 && (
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

function NewTask({
  onCreated,
}: {
  onCreated: (task: Task) => void;
}): ReactNode {
  const screen = useScreen();
  const [text, setText] = useState("");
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
        body: { text: value },
      });
      if (here()) {
        onCreated(task);
        setText("");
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
