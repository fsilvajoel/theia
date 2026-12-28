import { describe, expect, it } from "vitest";

import type { ChallengeCard } from "../api/tipos";
import { nextRound } from "./rodada";

const next: ChallengeCard = {
  id: "n",
  topic: "leitura",
  duration: 7,
  owner_nickname: "ana",
  day: 0,
  phase: "em_breve",
  marked_today: false,
  today: "2027-01-05",
  starts_on: "2027-01-05",
};

describe("próxima rodada", () => {
  it("só oferece ver para quem já participa", () => {
    expect(nextRound("n", [next], false)).toBe("ver");
    expect(nextRound("n", [], false)).toBe("entrar");
  });

  it("espera a lista, e sem ela oferece entrar", () => {
    expect(nextRound("n", null, false)).toBe("carregando");
    expect(nextRound("n", null, true)).toBe("entrar");
  });
});
