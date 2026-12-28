import { afterEach, describe, expect, it, vi } from "vitest";

import { ApiError } from "./api/erros";
import {
  currentSession,
  destinationFor,
  redirectIfExpired,
  visitorLanding,
} from "./sessao";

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

  it("o link de desligar o aviso é público", () => {
    expect(destinationFor(null, "/avisos/desligar")).toBeNull();
    expect(
      destinationFor(
        { nickname: null, email: "a@b.co", registered: false },
        "/avisos/desligar",
      ),
    ).toBeNull();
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

describe("visitorLanding", () => {
  it("sem sessão no início, mostra a apresentação", () => {
    expect(visitorLanding(null, "/")).toBe("/conheca");
  });

  it("nas outras telas, não interfere", () => {
    expect(visitorLanding(null, "/espaco")).toBeNull();
    expect(visitorLanding(null, "/conta")).toBeNull();
    expect(visitorLanding(null, "/entrar")).toBeNull();
  });

  it("quem tem sessão fica no início", () => {
    expect(
      visitorLanding(
        { nickname: "ana", email: "a@b.co", registered: true },
        "/",
      ),
    ).toBeNull();
  });
});

describe("redirectIfExpired", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  function stubLocation(pathname: string) {
    const replace = vi.fn();
    vi.stubGlobal("window", { location: { pathname, replace } });
    return replace;
  }

  it("no 401 vai para Entrar e guarda a tela", () => {
    const replace = stubLocation("/espaco");
    expect(redirectIfExpired(new ApiError(401, "sem_sessao"))).toBe(true);
    expect(replace).toHaveBeenCalledWith("/entrar?next=%2Fespaco");
  });

  it("outros erros ficam na tela", () => {
    const replace = stubLocation("/espaco");
    expect(redirectIfExpired(new ApiError(0, "sem_conexao"))).toBe(false);
    expect(redirectIfExpired(new Error("x"))).toBe(false);
    expect(replace).not.toHaveBeenCalled();
  });
});

describe("currentSession", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  const me = { nickname: "ana", email: "a@b.co", registered: true };

  it("devolve quem está dentro", async () => {
    vi.stubGlobal("fetch", async () => new Response(JSON.stringify(me)));
    await expect(currentSession()).resolves.toEqual(me);
  });

  it("sem sessão ou sem rede, segue como visitante", async () => {
    vi.stubGlobal(
      "fetch",
      async () => new Response('{"code":"sem_sessao"}', { status: 401 }),
    );
    await expect(currentSession()).resolves.toBeNull();
    vi.stubGlobal("fetch", async () => {
      throw new TypeError("fetch failed");
    });
    await expect(currentSession()).resolves.toBeNull();
  });
});
