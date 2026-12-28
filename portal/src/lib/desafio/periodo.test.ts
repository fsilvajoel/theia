import { describe, expect, it } from "vitest";

import type { ChallengeCard } from "../api/tipos";
import { canMarkToday } from "./periodo";

const card: ChallengeCard = {
  id: "c",
  topic: "leitura",
  duration: 7,
  owner_nickname: "ana",
  day: 0,
  phase: "em_breve",
  marked_today: false,
  today: "2027-01-05",
  starts_on: "2027-01-05",
};

describe("período no dia da pessoa", () => {
  it("vale o dia de quem lê, não a fase do criador", () => {
    expect(canMarkToday(card)).toBe(true);
    expect(
      canMarkToday({ ...card, phase: "encerrado", today: "2027-01-11" }),
    ).toBe(true);
    expect(
      canMarkToday({ ...card, phase: "fechado", today: "2027-01-12" }),
    ).toBe(false);
  });

  it("aguardando liberação nunca marca", () => {
    expect(canMarkToday({ ...card, phase: "aguardando" })).toBe(false);
  });

  it("sem o início, segue a fase", () => {
    const old = { ...card, starts_on: undefined };
    expect(canMarkToday(old)).toBe(false);
    expect(canMarkToday({ ...old, phase: "aberto" })).toBe(true);
  });
});
