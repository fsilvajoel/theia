import { describe, expect, it } from "vitest";

import { loginPath, parseLoginFragment, safeNext } from "./navegacao";

describe("navegacao", () => {
  it("recusa destino externo", () => {
    expect(safeNext("//mal.com")).toBe("/");
    expect(safeNext("/convite/" + "a".repeat(43))).toBe(
      "/convite/" + "a".repeat(43),
    );
  });

  it("aceita a sala de um desafio como destino", () => {
    const path = "/desafios/0f8fad5b-d9cb-469f-a165-70867728950e/sala";
    expect(safeNext(path)).toBe(path);
    expect(safeNext("/desafios/abc/sala")).toBe("/");
    expect(safeNext(`${path}/x`)).toBe("/");
  });

  it("aceita Meu jogo como destino", () => {
    expect(safeNext("/jogo")).toBe("/jogo");
    expect(safeNext("/ajuda")).toBe("/ajuda");
    expect(safeNext("/jogo/x")).toBe("/");
  });

  it("guarda a tela atual ao pedir login", () => {
    expect(loginPath("/espaco")).toBe("/entrar?next=%2Fespaco");
  });

  it("lê o token e o destino do link", () => {
    expect(parseLoginFragment("#token=abc&next=%2Fespaco")).toEqual({
      token: "abc",
      next: "/espaco",
    });
  });

  it("ignora link sem token", () => {
    expect(parseLoginFragment("#next=%2Fespaco")).toBeNull();
    expect(parseLoginFragment("")).toBeNull();
  });

  it("troca destino externo do link pelo Início", () => {
    expect(parseLoginFragment("#token=abc&next=%2F%2Fmal.com")).toEqual({
      token: "abc",
      next: "/",
    });
  });
});
