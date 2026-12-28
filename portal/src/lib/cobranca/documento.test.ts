import { describe, expect, it } from "vitest";

import { parseDocument } from "./documento";

// Números fictícios, só com dígitos verificadores coerentes.
describe("parseDocument", () => {
  it("aceita CPF com e sem pontuação", () => {
    expect(parseDocument("123.456.789-09")).toBe("12345678909");
    expect(parseDocument(" 12345678909 ")).toBe("12345678909");
  });

  it("aceita CNPJ numérico e com letras", () => {
    expect(parseDocument("11.222.333/0001-81")).toBe("11222333000181");
    expect(parseDocument("12.abc.345/01de-35")).toBe("12ABC34501DE35");
  });

  it("recusa dígito errado", () => {
    expect(parseDocument("123.456.789-00")).toBeNull();
    expect(parseDocument("11.222.333/0001-80")).toBeNull();
  });

  it("recusa repetição e formato estranho", () => {
    expect(parseDocument("111.111.111-11")).toBeNull();
    expect(parseDocument("00000000000000")).toBeNull();
    expect(parseDocument("1234567890")).toBeNull();
    expect(parseDocument("123 456 789 09")).toBeNull();
    expect(parseDocument("abc12345678909")).toBeNull();
    expect(parseDocument("")).toBeNull();
  });
});
