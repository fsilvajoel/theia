import { afterEach, describe, expect, it, vi } from "vitest";

import { api } from "./cliente";

function stubFetch(response: Response): ReturnType<typeof vi.fn> {
  const fetchMock = vi.fn(async (): Promise<Response> => response);
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

afterEach(() => {
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

describe("api (bordas)", () => {
  it("resposta 204 sem corpo devolve undefined", async () => {
    stubFetch(new Response(null, { status: 204 }));
    await expect(api<void>("/desafios/x", { method: "DELETE" })).resolves.toBe(
      undefined,
    );
  });

  it("DELETE sem corpo envia Content-Type JSON, mas nenhum corpo", async () => {
    const fetchMock = stubFetch(new Response(null, { status: 204 }));
    await api<void>("/desafios/x", { method: "DELETE" });
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/desafios/x",
      expect.objectContaining({
        method: "DELETE",
        body: undefined,
        headers: { "Content-Type": "application/json" },
      }),
    );
  });

  it("erro sem JSON (página de gateway) vira erro_inesperado com o status real", async () => {
    stubFetch(new Response("<html>502 Bad Gateway</html>", { status: 502 }));
    await expect(api("/eu")).rejects.toMatchObject({
      status: 502,
      code: "erro_inesperado",
      suggestion: undefined,
    });
  });

  it("200 com corpo que não é JSON vira erro_inesperado", async () => {
    stubFetch(new Response("ok, mas não é JSON", { status: 200 }));
    await expect(api("/eu")).rejects.toMatchObject({
      status: 200,
      code: "erro_inesperado",
    });
  });

  it("401 mantém o código do servidor e não inventa sugestão", async () => {
    stubFetch(
      new Response(JSON.stringify({ code: "sessao_expirada" }), { status: 401 }),
    );
    await expect(api("/eu")).rejects.toMatchObject({
      status: 401,
      code: "sessao_expirada",
      suggestion: undefined,
    });
  });

  it("corpo de erro com código de tipo errado cai em erro_inesperado", async () => {
    stubFetch(
      new Response(JSON.stringify({ code: 42, suggestion: null }), {
        status: 400,
      }),
    );
    await expect(api("/eu")).rejects.toMatchObject({
      status: 400,
      code: "erro_inesperado",
      suggestion: undefined,
    });
  });

  it("queda de rede no meio da leitura do corpo vira sem_conexao", async () => {
    const corteNoMeio = new ReadableStream<Uint8Array>({
      start(controller) {
        controller.enqueue(new TextEncoder().encode('{"id":'));
        controller.error(new TypeError("network error"));
      },
    });
    stubFetch(new Response(corteNoMeio, { status: 200 }));
    await expect(api("/eu")).rejects.toMatchObject({
      status: 0,
      code: "sem_conexao",
    });
  });

  it("estouro de 15 s durante a leitura do corpo também vira sem_conexao", async () => {
    // Mesmo truque do teste de `fetch`: o prazo é disparado à mão.
    const deadline = new AbortController();
    const timeout = vi
      .spyOn(AbortSignal, "timeout")
      .mockReturnValue(deadline.signal);
    const corpoTravado = new ReadableStream<Uint8Array>({
      start(controller) {
        deadline.signal.addEventListener("abort", () =>
          controller.error(deadline.signal.reason),
        );
      },
    });
    stubFetch(new Response(corpoTravado, { status: 200 }));

    const call = api("/eu");
    deadline.abort(new DOMException("tempo esgotado", "TimeoutError"));

    await expect(call).rejects.toMatchObject({
      status: 0,
      code: "sem_conexao",
    });
    expect(timeout).toHaveBeenCalledWith(15_000);
  });
});
