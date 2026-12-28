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
});
