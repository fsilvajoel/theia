import { describe, expect, it } from "vitest";

import { challengeName, feedText } from "./textos";

describe("textos do desafio", () => {
  it("usa só frases prontas", () => {
    expect(challengeName("leitura", "ana", 21)).toBe("Leitura · ana · 21 dias");
    expect(feedText("estudos", "ana", "2027-01-11", "2027-01-11")).toBe(
      "ana estudou hoje",
    );
    expect(feedText("leitura", "ana", "2027-01-10", "2027-01-11")).toBe(
      "ana leu ontem",
    );
    expect(feedText("leitura", "ana", "2027-01-08", "2027-01-11")).toBe(
      "ana leu em 08/01",
    );
  });
});
