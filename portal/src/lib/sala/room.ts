/** Regras de tela da sessão "Bora junto". */

import { ApiError } from "../api/erros";
import type {
  LiveRoom,
  RoomAnswer,
  RoomMode,
  RoomPerson,
  RoomView,
  Topic,
} from "../api/tipos";

const DOING: Readonly<Record<Topic, string>> = {
  estudos: "está estudando",
  leitura: "está lendo",
  idiomas: "está praticando um idioma",
  projeto: "está trabalhando no projeto",
  criacao: "está criando algo",
};

function doing(mode: RoomMode, topic: Topic): string {
  return mode === "neutro" ? "está focando" : DOING[topic];
}

export function presenceText(
  person: Pick<RoomPerson, "nickname" | "mode" | "is_me">,
  topic: Topic,
): string {
  const who = person.is_me ? "Você" : person.nickname;
  return `${who} ${doing(person.mode, topic)}`;
}

/** Como cada modo aparece na escolha antes de entrar. */
export function modeChoice(mode: RoomMode, topic: Topic): string {
  return `O grupo vê que você ${doing(mode, topic)}`;
}

export const MODES: readonly RoomMode[] = ["neutro", "assunto"];

export const ANSWERS: readonly { answer: RoomAnswer; label: string }[] = [
  { answer: "fiz", label: "Fiz" },
  { answer: "avancei", label: "Avancei" },
  { answer: "travei", label: "Travei" },
];

export function isAlone(room: LiveRoom): boolean {
  return room.am_in && room.people.length === 1;
}

/** O que a tela do desafio oferece. */
export type EntryState = "hidden" | "start" | "join" | "back" | "answer";

export function entryState(view: RoomView): EntryState {
  if (view.room) return view.room.am_in ? "back" : "join";
  if (view.running) return "start";
  return view.pending ? "answer" : "hidden";
}

/** 404 ao sair: já não está na sessão, basta atualizar a tela. */
export async function leaveRoom(
  send: () => Promise<void>,
): Promise<"left" | "gone"> {
  try {
    await send();
    return "left";
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) return "gone";
    throw error;
  }
}

const REFUSALS: Readonly<Record<string, string>> = {
  desafio_fora_de_andamento: "Esse desafio não está em andamento agora.",
  sessao_em_andamento:
    "A sessão ainda não terminou. Responda quando o relógio zerar.",
  prazo_encerrado: "O prazo para responder essa sessão acabou.",
  ja_respondida: "Essa sessão já foi respondida.",
};

/** Texto das recusas das salas; `null` deixa para o aviso comum. */
export function roomNotice(error: unknown): string | null {
  return error instanceof ApiError ? (REFUSALS[error.code] ?? null) : null;
}

/** O link do e-mail é `/avisos/desligar#{token}`. */
export function parseUnsubscribeToken(hash: string): string | null {
  const token = hash.replace(/^#/, "").replace(/^token=/, "");
  return /^[A-Za-z0-9._-]+$/.test(token) ? token : null;
}
