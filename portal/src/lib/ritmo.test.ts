import { describe, expect, it } from "vitest";

import { goalText, parseGoal, pointsText, rhythmNotes, WEIGHTS } from "./ritmo";

describe("pointsText", () => {
  it("singular, plural e dia sem nada", () => {
    expect(pointsText(0)).toBeNull();
    expect(pointsText(1)).toBe("Hoje: 1 ponto.");
    expect(pointsText(9)).toBe("Hoje: 9 pontos.");
  });
});

describe("meta diária", () => {
  it("mostra o andamento e a meta feita, sem cobrança", () => {
    expect(goalText(0, 5)).toBe("Meta de hoje: 0 de 5 pontos.");
    expect(goalText(6, 5)).toBe("Meta de hoje feita! Pontos: 6, meta: 5.");
  });

  it("aceita só inteiros dentro dos limites", () => {
    expect(parseGoal(" 5 ")).toBe(5);
    expect(["", "2", "1001", "4.5", "abc"].map(parseGoal)).toEqual(
      Array(5).fill(null),
    );
  });
});

describe("rhythmNotes", () => {
  it("não diz nada sem coringa nem resgate", () => {
    expect(rhythmNotes({})).toEqual([]);
  });

  it("avisa o coringa e o resgate usados", () => {
    expect(rhythmNotes({ joker_held: true })).toEqual([
      "Seu coringa da semana segurou seus dias seguidos ontem.",
    ]);
    expect(rhythmNotes({ rescued: true, streak: 7 })).toEqual([
      "Você usou o resgate: seus dias seguidos voltaram. Dias seguidos: 7.",
    ]);
  });

  it("oferece o resgate", () => {
    expect(rhythmNotes({ rescuable: 6 })).toEqual([
      "Uma tarefa de peso 3 ou mais hoje traz seus 6 dias de volta.",
    ]);
  });
});

describe("WEIGHTS", () => {
  it("são os três pesos com os nomes do WhatsApp", () => {
    expect(WEIGHTS.map((w) => [w.value, w.label])).toEqual([
      [1, "leve"],
      [3, "média"],
      [5, "crítica"],
    ]);
  });
});
