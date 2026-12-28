import type { Task, TaskList } from "./api/tipos";

/** Mudanças locais na lista, aplicadas só depois que a API confirma. */
export function addPending(list: TaskList, task: Task): TaskList {
  return { ...list, pending: [...list.pending, task] };
}

export function removePending(list: TaskList, id: string): TaskList {
  return { ...list, pending: list.pending.filter((task) => task.id !== id) };
}

export function moveToDone(list: TaskList, id: string): TaskList {
  const task = list.pending.find((item) => item.id === id);
  if (!task) {
    return list;
  }
  return {
    ...removePending(list, id),
    done_today: [...list.done_today, task],
  };
}
