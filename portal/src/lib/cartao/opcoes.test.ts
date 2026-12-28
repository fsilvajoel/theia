import { describe, expect, it } from "vitest";

import { cardKey, imagePath, infoPath } from "./opcoes";

const NONE = { points: false, nickname: false };

describe("caminhos do cartão", () => {
  it("manda as duas opções como 0 ou 1", () => {
    expect(infoPath("d1", NONE)).toBe("/desafios/d1/cartao?pontos=0&apelido=0");
    expect(imagePath("d1", "alto", { points: true, nickname: false })).toBe(
      "/desafios/d1/cartao.png?formato=alto&pontos=1&apelido=0",
    );
  });

  it("separa cada combinação", () => {
    const keys = (["alto", "quadrado"] as const).flatMap((format) =>
      [false, true].flatMap((points) =>
        [false, true].map((nickname) =>
          cardKey(format, { points, nickname }),
        ),
      ),
    );
    expect(new Set(keys).size).toBe(8);
  });
});
