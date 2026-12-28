import { describe, expect, it } from "vitest";

import { loginPath, safeNext } from "./navegacao";

describe("navegacao", () => {
  it("recusa destino externo", () => {
    expect(safeNext("//mal.com")).toBe("/");
    expect(safeNext("/convite/" + "a".repeat(43))).toBe(
      "/convite/" + "a".repeat(43),
    );
  });

  it("guarda a tela atual ao pedir login", () => {
    expect(loginPath("/espaco")).toBe("/entrar?next=%2Fespaco");
  });
});
