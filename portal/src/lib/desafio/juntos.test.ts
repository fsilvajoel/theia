import { describe, expect, it } from "vitest";

import type { HomeCard, RoomPerson } from "../api/tipos";
import {
  endText,
  groupGain,
  groupText,
  roomLabel,
  withCardMark,
} from "./juntos";

const card: HomeCard = {
  id: "a",
  topic: "leitura",
  duration: 7,
  owner_nickname: "ana",
  day: 2,
  phase: "aberto",
  marked_today: false,
  today: "2027-01-11",
  starts_on: "2027-01-10",
  group_total: 3,
  group_goal: 17,
  points: 1,
  focusing: [],
};

const person = (is_me: boolean): RoomPerson => ({
  nickname: is_me ? "ana" : "leo",
  mode: "neutro",
  is_me,
});

describe("groupText", () => {
  it("mostra a meta quando há uma", () => {
    expect(groupText(3, 17)).toBe("Grupo: 3 de 17 dias");
    expect(groupText(1, null)).toBe("Grupo: 1 dia ativo");
    expect(groupText(3, null)).toBe("Grupo: 3 dias ativos");
  });
});

describe("roomLabel", () => {
  it("some com as salas desligadas ou fora do andamento", () => {
    expect(roomLabel({ ...card, focusing: null })).toBeNull();
    expect(roomLabel({ ...card, phase: "em_breve" })).toBeNull();
    expect(roomLabel({ ...card, phase: "encerrado" })).toBeNull();
  });

  it("chama para entrar ou voltar", () => {
    expect(roomLabel(card)).toBe("Bora junto");
    expect(roomLabel({ ...card, focusing: [person(false)] })).toBe(
      "Bora junto",
    );
    expect(roomLabel({ ...card, focusing: [person(true)] })).toBe(
      "Voltar à sessão",
    );
  });
});

describe("withCardMark", () => {
  it("marca e desfaz só o cartão tocado, sem adivinhar o total do grupo", () => {
    const other = { ...card, id: "b" };
    const [first, second] = withCardMark("a", true)([card, other]);
    expect(first).toEqual({ ...card, marked_today: true, points: 2 });
    expect(second).toEqual(other);
    expect(withCardMark("a", false)([first])[0]).toEqual(card);
  });
});

describe("groupGain", () => {
  it("só hoje promete um dia a mais", () => {
    expect(groupGain("2027-01-11", "2027-01-11")).toBe(
      "Você somou 1 dia ao grupo.",
    );
    // Ontem pode já ter sido contado por algo privado.
    expect(groupGain("2027-01-10", "2027-01-11")).toBe(
      "Seu dia de ontem conta para o grupo.",
    );
  });
});

describe("endText", () => {
  it("muda quando a meta foi batida", () => {
    expect(endText(17, 17)).toBe(
      "Meta batida! Juntos, vocês somaram 17 dias ativos.",
    );
    expect(endText(16, 17)).toBe("Juntos, vocês somaram 16 dias ativos.");
  });

  it("sem total visível não fala em número", () => {
    expect(endText(null, null)).toBe(
      "Desafio encerrado. Vocês fizeram isso juntos.",
    );
  });
});
