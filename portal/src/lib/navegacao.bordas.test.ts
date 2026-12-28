import { describe, expect, it } from "vitest";

import { loginPath, parseLoginFragment, safeNext } from "./navegacao";

describe("navegacao (bordas)", () => {
  it("recusa URL absoluta externa, mesmo com tela conhecida no caminho", () => {
    expect(safeNext("https://mal.com/espaco")).toBe("/");
    expect(safeNext("https://mal.com")).toBe("/");
    expect(safeNext("javascript:alert(1)")).toBe("/");
  });

  it("recusa barra dupla antes de tela conhecida", () => {
    expect(safeNext("//espaco")).toBe("/");
    expect(safeNext("/espaco//")).toBe("/");
  });

  it("recusa barra invertida, que navegadores tratam como barra", () => {
    expect(safeNext("/\\mal.com")).toBe("/");
    expect(safeNext("\\\\mal.com")).toBe("/");
    expect(safeNext("/espaco\\..\\conta")).toBe("/");
  });

  it("não aceita barra final nem query em tela conhecida", () => {
    expect(safeNext("/espaco/")).toBe("/");
    expect(safeNext("/conta?x=1")).toBe("/");
  });

  it("sem destino (null) vai ao Início", () => {
    expect(safeNext(null)).toBe("/");
  });

  it("login guarda o destino codificado e troca destino externo pelo Início", () => {
    expect(loginPath("/desafios/novo")).toBe(
      "/entrar?next=%2Fdesafios%2Fnovo",
    );
    expect(loginPath("https://mal.com")).toBe("/entrar?next=%2F");
  });

  it("fragmento com token vazio não conta como token", () => {
    expect(parseLoginFragment("#token=&next=%2Fespaco")).toBeNull();
  });

  it("fragmento sem destino usa o Início", () => {
    expect(parseLoginFragment("#token=abc")).toEqual({
      token: "abc",
      next: "/",
    });
  });

  it("lê o fragmento mesmo sem o # inicial", () => {
    expect(parseLoginFragment("token=abc&next=%2Fconta")).toEqual({
      token: "abc",
      next: "/conta",
    });
  });

  it("fragmento com barra invertida no destino cai no Início", () => {
    expect(parseLoginFragment("#token=abc&next=%5C%5Cmal.com")).toEqual({
      token: "abc",
      next: "/",
    });
  });
});
