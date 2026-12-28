import { afterEach, describe, expect, it, vi } from "vitest";

import { ApiError } from "./api/erros";
import {
  confirmFailure,
  linkErrorMessage,
  loadLoginModes,
  passwordErrorMessage,
} from "./login";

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

describe("linkErrorMessage", () => {
  it.each([
    ["email_invalido", "Confira o e-mail."],
    ["requisicao_invalida", "Confira o e-mail."],
    ["email_indisponivel", "A entrada por link não está disponível agora."],
    ["muitas_tentativas", "Muitos pedidos seguidos. Espere um pouco e tente de novo."],
    ["sem_conexao", "Não deu para enviar. Tente de novo."],
  ])("%s", (code, message) => {
    expect(linkErrorMessage(new ApiError(400, code))).toBe(message);
  });
});

describe("confirmFailure", () => {
  it.each(["link_invalido", "requisicao_invalida"])(
    "%s: pede outro link",
    (code) => {
      expect(confirmFailure(new ApiError(400, code))).toEqual({
        state: "invalid",
      });
    },
  );

  it("limite de pedidos: diz para esperar e mantém o link", () => {
    expect(confirmFailure(new ApiError(429, "muitas_tentativas"))).toEqual({
      state: "retry",
      message: expect.stringContaining("Espere um pouco") as string,
    });
  });

  it("sem conexão: dá para tentar de novo", () => {
    expect(confirmFailure(new ApiError(0, "sem_conexao"))).toEqual({
      state: "retry",
      message: "Não deu para entrar agora. Tente de novo.",
    });
  });
});
