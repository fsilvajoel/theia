/** Horário opcional da tarefa. Só existe com os avisos da web ligados no servidor. */

import type { WebNoticeState } from "./api/tipos";

const NOW_BEFORE_MS = 5 * 60_000;
const NOW_AFTER_MS = 30 * 60_000;

/** Próxima ocorrência de `HH:MM` no relógio do aparelho; `undefined` sem horário. */
export function dueFrom(time: string, now: Date): string | undefined {
  const match = /^(\d{2}):(\d{2})/.exec(time);
  if (!match) return undefined;
  const due = new Date(now);
  due.setHours(Number(match[1]), Number(match[2]), 0, 0);
  if (due.getTime() < now.getTime() - 59_000) due.setDate(due.getDate() + 1);
  return due.toISOString();
}

export interface DueLabel {
  text: string;
  state: "agora" | "passou" | null;
}

const two = (value: number): string => String(value).padStart(2, "0");

export function dueLabel(due: string, now: Date): DueLabel {
  const date = new Date(due);
  const hour = `${two(date.getHours())}:${two(date.getMinutes())}`;
  const tomorrow = new Date(now);
  tomorrow.setDate(tomorrow.getDate() + 1);
  const day =
    date.toDateString() === now.toDateString()
      ? ""
      : date.toDateString() === tomorrow.toDateString()
        ? "amanhã, "
        : `${two(date.getDate())}/${two(date.getMonth() + 1)}, `;
  const late = now.getTime() - date.getTime();
  const state =
    late > NOW_AFTER_MS ? "passou" : late >= -NOW_BEFORE_MS ? "agora" : null;
  return { text: `${day}${hour}`, state };
}

export function timeHint(state: WebNoticeState): "link" | "turn-on" | null {
  if (!state.linked) return "link";
  return state.on ? null : "turn-on";
}
