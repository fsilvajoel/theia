import { afterEach, describe, expect, it, vi } from "vitest";

import { fetchCardImage } from "./imagem";

afterEach(() => vi.unstubAllGlobals());

function answer(response: Response): void {
  vi.stubGlobal("fetch", vi.fn(async () => response));
}

describe("fetchCardImage", () => {
  it("devolve o PNG, pedido com a sessão", async () => {
    answer(
      new Response("png", {
        headers: { "Content-Type": "image/png", "X-Card-Text": "S%C3%B3%20eu" },
      }),
    );
    const image = await fetchCardImage("/desafios/d1/cartao.png");
    expect([image.blob.size, image.text]).toEqual([3, "Só eu"]);
    expect(fetch).toHaveBeenCalledWith(
      "/api/desafios/d1/cartao.png",
      expect.objectContaining({ credentials: "same-origin" }),
    );
  });

  it.each([
    [409, '{"code":"ainda_nao"}', "ainda_nao"],
    [429, "devagar", "erro_inesperado"],
    [404, "null", "erro_inesperado"],
  ])("vira ApiError no status %i", async (status, body, code) => {
    answer(new Response(body, { status }));
    await expect(fetchCardImage("/x")).rejects.toMatchObject({ status, code });
  });

  it("recusa resposta que não é PNG", async () => {
    answer(new Response("<html>", { headers: { "Content-Type": "text/html" } }));
    await expect(fetchCardImage("/x")).rejects.toMatchObject({
      code: "erro_inesperado",
    });
  });

  it("recusa PNG sem o texto", async () => {
    answer(new Response("png", { headers: { "Content-Type": "image/png" } }));
    await expect(fetchCardImage("/x")).rejects.toMatchObject({
      code: "erro_inesperado",
    });
  });

  it("sem rede vira sem_conexao", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => Promise.reject(new TypeError())));
    await expect(fetchCardImage("/x")).rejects.toMatchObject({
      status: 0,
      code: "sem_conexao",
    });
  });
});
