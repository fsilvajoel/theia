import type { Celebration, CompletionResult, Task, TaskList } from "./api/tipos";

export type Action = "done" | "discard";

export interface Row {
  action: Action;
  /** `saving` e `gone` ficam fora da lista; `error` volta ao lugar original. */
  status: "saving" | "error" | "gone";
}

/**
 * O que o servidor mandou, mais o que a pessoa já tocou. A remoção otimista não
 * mexe em `pending`: só esconde, então a posição original se mantém.
 */
export interface Board {
  pending: Task[];
  done: Task[];
  rows: Readonly<Record<string, Row>>;
}

/** Aplica uma lista recém-chegada sem repor o que já saiu nem o que está indo. */
export function load(board: Board | null, list: TaskList): Board {
  const rows = board?.rows ?? {};
  const known = new Set(list.done_today.map((task) => task.id));
  // Uma lista antiga pode não trazer o que acabou de ser feito.
  const missing = (board?.done ?? []).filter(
    (task) => rows[task.id]?.status === "gone" && !known.has(task.id),
  );
  return {
    pending: list.pending,
    done: [...list.done_today, ...missing],
    rows,
  };
}

export function visible(board: Board): Task[] {
  return board.pending.filter((task) => {
    const status = board.rows[task.id]?.status;
    return status === undefined || status === "error";
  });
}

function setRow(board: Board, id: string, row: Row): Board {
  return { ...board, rows: { ...board.rows, [id]: row } };
}

export function start(board: Board, id: string, action: Action): Board {
  return setRow(board, id, { action, status: "saving" });
}

export function succeed(board: Board, task: Task, action: Action): Board {
  const next = setRow(board, task.id, { action, status: "gone" });
  if (action !== "done" || next.done.some((item) => item.id === task.id)) {
    return next;
  }
  return { ...next, done: [...next.done, task] };
}

export function fail(board: Board, id: string, action: Action): Board {
  return setRow(board, id, { action, status: "error" });
}

/** A API não conhece mais a tarefa (404): some, sem contar como feita aqui. */
export function vanish(board: Board, id: string, action: Action): Board {
  return setRow(board, id, { action, status: "gone" });
}

/**
 * Ao sair da tela as respostas passam a ser ignoradas; a próxima lista é que
 * diz o que aconteceu com os envios em andamento.
 */
export function forgetSaving(board: Board): Board {
  return {
    ...board,
    rows: Object.fromEntries(
      Object.entries(board.rows).filter(([, row]) => row.status !== "saving"),
    ),
  };
}

export function reweigh(
  board: Board,
  id: string,
  weight: NonNullable<Task["weight"]>,
): Board {
  return {
    ...board,
    pending: board.pending.map((task) =>
      task.id === id ? { ...task, weight } : task,
    ),
  };
}

export function add(board: Board, task: Task): Board {
  return board.pending.some((item) => item.id === task.id)
    ? board
    : { ...board, pending: [...board.pending, task] };
}

export interface Party {
  celebration: Celebration;
  active_days: number;
}

/** Ao tocar em outra tarefa, só a comemoração de marco continua na tela. */
export function keepMilestone(party: Party | null): Party | null {
  return party?.celebration === "milestone" ? party : null;
}

/** Festa curta nunca toma o lugar de um marco. */
export function celebrate(
  party: Party | null,
  result: CompletionResult,
): Party | null {
  if (result.celebration !== "milestone" && keepMilestone(party)) {
    return party;
  }
  return {
    celebration: result.celebration,
    active_days: result.active_days,
  };
}

export const TAP_GUARD_MS = 400;

/**
 * Logo depois que uma linha sai, a vizinha sobe para baixo do dedo: o segundo
 * toque de um toque duplo não pode agir nela. Os dois valores são do mesmo
 * relógio, em milissegundos.
 */
export function tapAllowed(removedAt: number | null, now: number): boolean {
  return removedAt === null || now - removedAt >= TAP_GUARD_MS;
}

export type CreateError = "invalid" | "limit" | "save";

/** O que dizer quando a tarefa não é anotada. */
export function createError(code: string): CreateError {
  if (code === "texto_invalido") return "invalid";
  return code === "limite_de_tarefas" ? "limit" : "save";
}
