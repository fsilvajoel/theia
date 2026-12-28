import { describe, expect, it } from "vitest";

import { ApiError } from "../api/erros";
import { mayOpenAdmin } from "./gate";
import {
  adminMessage,
  needsCode,
  parseInteger,
  parseModels,
  parsePace,
} from "./panel";

const answering = (status: number): typeof fetch =>
  () => Promise.resolve(new Response(null, { status }));

describe("mayOpenAdmin", () => {
  it("só abre com 200 da API", async () => {
    expect(await mayOpenAdmin("http://api", "a=1", answering(200))).toBe(true);
    for (const status of [204, 302, 401, 403, 404, 500]) {
      expect(await mayOpenAdmin("http://api", "a=1", answering(status))).toBe(false);
    }
  });

  it("nega sem cookie e com a API fora", async () => {
    expect(await mayOpenAdmin("http://api", null, answering(200))).toBe(false);
    const down: typeof fetch = () => Promise.reject(new Error("fora"));
    expect(await mayOpenAdmin("http://api", "a=1", down)).toBe(false);
  });
});

describe("formulários", () => {
  it("lê um modelo por linha", () => {
    expect(parseModels(" a/um \n\n b/dois\n")).toEqual(["a/um", "b/dois"]);
  });

  it("aceita só inteiro", () => {
    expect(parseInteger(" 20 ")).toBe(20);
    expect(parseInteger("2,5")).toBeNull();
    expect(parseInteger("-1")).toBeNull();
    expect(parseInteger("")).toBeNull();
  });

  it("converte a faixa de segundos", () => {
    expect(parsePace("1,5", "2", 30_000)).toEqual({
      min_ms: 1500,
      max_ms: 2000,
    });
    expect(parsePace("3", "2", 30_000)).toBeNull();
    expect(parsePace("0", "31", 30_000)).toBeNull();
    expect(parsePace("", "2", 30_000)).toBeNull();
  });

  it("traduz os códigos da API", () => {
    expect(adminMessage(new ApiError(429, "muitas_tentativas"))).toContain(
      "Tentativas",
    );
    expect(adminMessage(new Error("x"))).toContain("Não deu");
    expect(needsCode(new ApiError(403, "mfa_necessario"))).toBe(true);
    expect(needsCode(new ApiError(403, "origem_invalida"))).toBe(false);
  });
});
