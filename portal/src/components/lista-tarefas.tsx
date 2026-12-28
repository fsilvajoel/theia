"use client";

import Image from "next/image";
import Link from "next/link";
import {
  useCallback,
  useEffect,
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
import { addPending, moveToDone, removePending } from "@/lib/tarefas";

type Action = "done" | "discard";
type RowState = { action: Action; status: "saving" | "error" };

interface Props {
  /** No Início: poucas tarefas, só "Fiz". Sem limite: o Meu espaço completo. */
  limit?: number;
  onCompleted?: (result: CompletionResult) => void;
}

export function ListaTarefas({ limit, onCompleted }: Props): ReactNode {
  const full = limit === undefined;
  const screen = useScreen();
  const [list, setList] = useState<TaskList | null>(null);
  const [loadError, setLoadError] = useState(false);
  const [rows, setRows] = useState<Record<string, RowState>>({});
  const [party, setParty] = useState<(CompletionResult & { id: string }) | null>(
    null,
  );

  const load = useCallback(() => {
    const here = screen();
    api<TaskList>("/tarefas")
      .then((data) => {
        if (here()) {
          setList(data);
          setRows({});
          setLoadError(false);
        }
      })
      .catch((error: unknown) => {
        if (here() && !redirectIfExpired(error)) {
          setLoadError(true);
        }
      });
  }, [screen]);

  useEffect(load, [load]);

  function setRow(id: string, row: RowState | null): void {
    setRows((current) => {
      const next = { ...current };
      if (row) {
        next[id] = row;
      } else {
        delete next[id];
      }
      return next;
    });
  }

  async function act(task: Task, action: Action): Promise<void> {
    const here = screen();
    const path = `/tarefas/${task.id}`;
    setRow(task.id, { action, status: "saving" });
    setParty(null);
    try {
      if (action === "done") {
        const result = await api<CompletionResult>(`${path}/concluir`, {
          method: "POST",
        });
        if (!here()) {
          return;
        }
        setList((current) => current && moveToDone(current, task.id));
        setParty({ ...result, id: task.id });
        onCompleted?.(result);
      } else {
        await api<void>(`${path}/descartar`, { method: "POST" });
        if (!here()) {
          return;
        }
        setList((current) => current && removePending(current, task.id));
      }
      setRow(task.id, null);
    } catch (error) {
      if (!here() || redirectIfExpired(error)) {
        return;
      }
      // Já saiu por outro caminho: basta buscar a lista de novo.
      if (error instanceof ApiError && error.status === 404) {
        load();
        return;
      }
      setRow(task.id, { action, status: "error" });
    }
  }

  if (list === null) {
    return loadError ? (
      <div role="alert" className="flex flex-col items-start gap-2">
        <p>Não deu para carregar suas tarefas.</p>
        <Button variant="secondary" onClick={load}>
          Tentar de novo
        </Button>
      </div>
    ) : (
      <p role="status" className="text-muted-foreground">
        Carregando…
      </p>
    );
  }

  const visible = list.pending.slice(0, limit);

  return (
    <div className="flex flex-col gap-4">
      {full && (
        <NewTask
          onCreated={(task) =>
            setList((current) => current && addPending(current, task))
          }
        />
      )}

      {party && (
        <Festa
          key={party.id}
          kind={party.celebration}
          activeDays={party.active_days}
        />
      )}

      {visible.length === 0 ? (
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
          {visible.map((task) => {
            const row = rows[task.id];
            const saving = row?.status === "saving";
            return (
              <li
                key={task.id}
                className="flex flex-col gap-2 rounded-2xl bg-card p-3 ring-1 ring-foreground/10"
              >
                <div className="flex items-center gap-3">
                  <p
                    className={`min-w-0 flex-1 text-base wrap-anywhere ${
                      saving ? "text-muted-foreground line-through" : ""
                    }`}
                  >
                    {task.text}
                  </p>
                  <Button
                    disabled={saving}
                    onClick={() => void act(task, "done")}
                    aria-label={`Fiz: ${task.text}`}
                  >
                    Fiz
                  </Button>
                  {full && (
                    <Button
                      variant="ghost"
                      className="px-2 text-muted-foreground"
                      disabled={saving}
                      onClick={() => void act(task, "discard")}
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
                      onClick={() => void act(task, row.action)}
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

      {!full && list.pending.length > 0 && (
        <Link
          href="/espaco"
          className={buttonVariants({ variant: "link", className: "self-start px-0" })}
        >
          Ver tudo no Meu espaço
        </Link>
      )}

      {full && list.done_today.length > 0 && (
        <section aria-labelledby="done-today" className="mt-2">
          <h2 id="done-today" className="text-lg">
            Feito hoje
          </h2>
          <ul className="mt-2 flex flex-col gap-1 text-muted-foreground">
            {list.done_today.map((task) => (
              <li key={task.id} className="flex gap-2 wrap-anywhere">
                <span aria-hidden>✓</span>
                <span className="min-w-0">{task.text}</span>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}

function NewTask({
  onCreated,
}: {
  onCreated: (task: Task) => void;
}): ReactNode {
  const screen = useScreen();
  const [text, setText] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<"invalid" | "save" | null>(null);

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
      setError(
        failure instanceof ApiError && failure.code === "texto_invalido"
          ? "invalid"
          : "save",
      );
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
