import { describe, expect, it } from "vitest";

import { destinationFor } from "./sessao";

describe("destinationFor", () => {
  it("manda para entrar e guarda a volta", () => {
    expect(destinationFor(null, "/espaco")).toBe("/entrar?next=%2Fespaco");
  });

  it("cadastro pendente guarda o convite", () => {
    expect(
      destinationFor(
        { nickname: null, email: "a@b.co", registered: false },
        "/convite/" + "a".repeat(43),
      ),
    ).toBe("/cadastro?next=%2Fconvite%2F" + "a".repeat(43));
  });

  it("não redireciona quem está pronto", () => {
    expect(
      destinationFor(
        { nickname: "ana", email: "a@b.co", registered: true },
        "/",
      ),
    ).toBeNull();
  });
});
