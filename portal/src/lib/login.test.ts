import { afterEach, describe, expect, it, vi } from "vitest";

import { ApiError } from "./api/erros";
import { loadLoginModes, passwordErrorMessage } from "./login";

afterEach(() => vi.unstubAllGlobals());

function answer(status: number, body: unknown): void {
  vi.stubGlobal(
    "fetch",
    vi.fn(async () => new Response(JSON.stringify(body), { status })),
  );
}

describe("loadLoginModes", () => {
  it("usa o que a API informa", async () => {
    answer(200, { email_link: false, password: true });
    await expect(loadLoginModes()).resolves.toEqual({
      email_link: false,
      password: true,
    });
  });

  it("API sem a rota: só o link por e-mail", async () => {
    answer(404, { detail: "Not Found" });
    await expect(loadLoginModes()).resolves.toEqual({
      email_link: true,
      password: false,
    });
  });

  it("outra falha não adivinha o modo", async () => {
    answer(502, {});
    await expect(loadLoginModes()).rejects.toBeInstanceOf(ApiError);
  });
});

describe("passwordErrorMessage", () => {
  it.each([
    ["credenciais_invalidas", "E-mail ou senha não conferem."],
    ["muitas_tentativas", "Muitas tentativas. Espere um pouco e tente de novo."],
    ["erro_inesperado", "Não deu para entrar agora. Tente de novo."],
  ])("%s", (code, message) => {
    expect(passwordErrorMessage(new ApiError(400, code))).toBe(message);
  });
});
