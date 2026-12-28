import { afterEach, describe, expect, it, vi } from "vitest";

import { api } from "./cliente";

function mockFetch(status: number, body: unknown): void {
  vi.stubGlobal(
    "fetch",
    vi.fn(async () => new Response(JSON.stringify(body), { status })),
  );
}

function mockFetchRejects(): void {
  vi.stubGlobal(
    "fetch",
    vi.fn(async () => {
      throw new TypeError("fetch failed");
    }),
  );
}

afterEach(() => {
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

describe("api", () => {
  it("transforma erro da API em ApiError", async () => {
    mockFetch(409, { code: "apelido_ocupado", suggestion: "ana_1" });
    await expect(api("/eu")).rejects.toMatchObject({
      status: 409,
      code: "apelido_ocupado",
      suggestion: "ana_1",
    });
  });

  it("sem rede vira codigo sem_conexao", async () => {
    mockFetchRejects();
    await expect(api("/eu")).rejects.toMatchObject({ code: "sem_conexao" });
  });

  it("abandona a chamada sem resposta em 15 s", async () => {
    // AbortSignal.timeout não segue o relógio falso: o estouro é disparado à mão.
    const deadline = new AbortController();
    const timeout = vi
      .spyOn(AbortSignal, "timeout")
      .mockReturnValue(deadline.signal);
    vi.stubGlobal(
      "fetch",
      vi.fn(
        (_url: string, init: RequestInit) =>
          new Promise<Response>((_resolve, reject) => {
            init.signal?.addEventListener("abort", () =>
              reject(init.signal?.reason),
            );
          }),
      ),
    );

    const call = api("/eu");
    deadline.abort(new DOMException("tempo esgotado", "TimeoutError"));

    await expect(call).rejects.toMatchObject({
      status: 0,
      code: "sem_conexao",
    });
    expect(timeout).toHaveBeenCalledWith(15_000);
  });
});
