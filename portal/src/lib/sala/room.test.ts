import { describe, expect, it, vi } from "vitest";

import { ApiError } from "../api/erros";
import type { LiveRoom, RoomView, Topic } from "../api/tipos";
import {
  entryState,
  isAlone,
  leaveRoom,
  parseUnsubscribeToken,
  presenceText,
  roomNotice,
} from "./room";

const room = (amIn: boolean, count: number): LiveRoom => ({
  id: "s1",
  ends_at: "2026-12-28T13:25:00Z",
  am_in: amIn,
  people: Array.from({ length: count }, (_, index) => ({
    nickname: `p${index}`,
    mode: "neutro",
    is_me: amIn && index === 0,
  })),
});

const view = (patch: Partial<RoomView>): RoomView => ({
  topic: "leitura",
  running: true,
  server_now: "2026-12-28T13:00:00Z",
  room: null,
  pending: null,
  ...patch,
});

const pending: RoomView["pending"] = {
  session_id: "s0",
  ended_at: "2026-12-28T12:00:00Z",
  mode: "neutro",
  answer_until: "2026-12-30T03:00:00Z",
};

describe("frases de presença", () => {
  const person = { nickname: "Ana", is_me: false };

  it("neutro", () => {
    expect(presenceText({ ...person, mode: "neutro" }, "leitura")).toBe(
      "Ana está focando",
    );
  });

  it.each<[Topic, string]>([
    ["estudos", "Ana está estudando"],
    ["leitura", "Ana está lendo"],
    ["idiomas", "Ana está praticando um idioma"],
    ["projeto", "Ana está trabalhando no projeto"],
    ["criacao", "Ana está criando algo"],
  ])("assunto %s", (topic, text) => {
    expect(presenceText({ ...person, mode: "assunto" }, topic)).toBe(text);
  });

  it("fala com quem lê por você", () => {
    expect(
      presenceText({ ...person, is_me: true, mode: "neutro" }, "leitura"),
    ).toBe("Você está focando");
  });
});

describe("sala", () => {
  it("só eu quando estou dentro e não há mais ninguém", () => {
    expect(isAlone(room(true, 1))).toBe(true);
    expect(isAlone(room(true, 2))).toBe(false);
    expect(isAlone(room(false, 1))).toBe(false);
  });

  it("escolhe a entrada na tela do desafio", () => {
    expect(entryState(view({}))).toBe("start");
    expect(entryState(view({ room: room(false, 1) }))).toBe("join");
    expect(entryState(view({ room: room(true, 1), running: false }))).toBe(
      "back",
    );
    expect(entryState(view({ running: false, pending }))).toBe("answer");
    expect(entryState(view({ running: false }))).toBe("hidden");
  });
});

describe("sair", () => {
  it("volta ao desafio quando dá certo", async () => {
    const send = vi.fn(async () => {});
    await expect(leaveRoom(send)).resolves.toBe("left");
  });

  it("com 404 só atualiza a tela", async () => {
    await expect(
      leaveRoom(async () => {
        throw new ApiError(404, "nao_encontrado");
      }),
    ).resolves.toBe("gone");
  });

  it("outro erro sobe", async () => {
    await expect(
      leaveRoom(async () => {
        throw new ApiError(0, "sem_conexao");
      }),
    ).rejects.toThrow("sem_conexao");
  });
});

describe("recusas", () => {
  it.each([
    "desafio_fora_de_andamento",
    "sessao_em_andamento",
    "prazo_encerrado",
    "ja_respondida",
  ])("tem texto para %s", (code) => {
    expect(roomNotice(new ApiError(409, code))).toEqual(expect.any(String));
  });

  it("deixa o resto para o aviso comum", () => {
    expect(roomNotice(new ApiError(0, "sem_conexao"))).toBeNull();
    expect(roomNotice(new ApiError(404, "nao_encontrado"))).toBeNull();
    expect(roomNotice(new Error("x"))).toBeNull();
  });
});

describe("link para desligar o aviso", () => {
  it("lê o token do fragmento", () => {
    expect(parseUnsubscribeToken("#abc123.Zz_-9")).toBe("abc123.Zz_-9");
    expect(parseUnsubscribeToken("#token=abc.def")).toBe("abc.def");
  });

  it("recusa vazio ou estranho", () => {
    expect(parseUnsubscribeToken("")).toBeNull();
    expect(parseUnsubscribeToken("#")).toBeNull();
    expect(parseUnsubscribeToken("#token=")).toBeNull();
    expect(parseUnsubscribeToken("#a b")).toBeNull();
  });
});
