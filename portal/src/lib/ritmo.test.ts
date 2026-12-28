import { describe, expect, it } from "vitest";

import { pointsText, rhythmNotes, WEIGHTS } from "./ritmo";

describe("pointsText", () => {
  it("singular, plural e dia sem nada", () => {
    expect(pointsText(0)).toBeNull();
    expect(pointsText(1)).toBe("Hoje: 1 ponto.");
    expect(pointsText(9)).toBe("Hoje: 9 pontos.");
  });
});

describe("rhythmNotes", () => {
  it("não diz nada sem coringa nem resgate", () => {
    expect(rhythmNotes({})).toEqual([]);
  });

  it("avisa o coringa e o resgate usados", () => {
    expect(rhythmNotes({ joker_held: true })).toEqual([
      "Seu coringa da semana segurou a sequência ontem.",
    ]);
    expect(rhythmNotes({ rescued: true, streak: 7 })).toEqual([
      "Você usou o resgate: sua sequência voltou, com 7 dias.",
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
