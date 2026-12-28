import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { startPolling } from "./atualizacao";

class FakeDocument extends EventTarget {
  visibilityState: "visible" | "hidden" = "visible";
}

describe("startPolling (bordas)", () => {
  let page: FakeDocument;

  beforeEach(() => {
    vi.useFakeTimers();
    page = new FakeDocument();
    vi.stubGlobal("document", page);
  });

  afterEach(() => {
    vi.useRealTimers();
    vi.unstubAllGlobals();
  });

  it("chamada lenta bloqueia as voltas até terminar e depois retoma", async () => {
    let terminar: () => void = () => {};
    const lenta = vi.fn(
      () =>
        new Promise<void>((resolve) => {
          terminar = resolve;
        }),
    );
    const parar = startPolling(lenta, 15_000);

    await vi.advanceTimersByTimeAsync(30_000);
    expect(lenta).toHaveBeenCalledTimes(1);

    terminar();
    await vi.advanceTimersByTimeAsync(15_000);
    expect(lenta).toHaveBeenCalledTimes(2);
    parar();
  });

  it("voltar à aba durante uma chamada pendente não dispara outra", async () => {
    const pendente = vi.fn(() => new Promise<void>(() => {}));
    const parar = startPolling(pendente, 15_000);
    expect(pendente).toHaveBeenCalledTimes(1);

    page.dispatchEvent(new Event("visibilitychange"));
    page.dispatchEvent(new Event("visibilitychange"));
    expect(pendente).toHaveBeenCalledTimes(1);
    parar();
  });

  it("erro numa volta não para o polling", async () => {
    let falhas = 1;
    const instavel = vi.fn(async (): Promise<void> => {
      if (falhas > 0) {
        falhas -= 1;
        throw new Error("rede");
      }
    });
    const parar = startPolling(instavel, 15_000);

    await vi.advanceTimersByTimeAsync(15_000);
    expect(instavel).toHaveBeenCalledTimes(2);
    parar();
  });

  it("a função de parada cancela o intervalo e o retorno da aba", async () => {
    const load = vi.fn(async (): Promise<void> => {});
    const parar = startPolling(load, 15_000);
    expect(load).toHaveBeenCalledTimes(1);

    parar();
    await vi.advanceTimersByTimeAsync(60_000);
    page.dispatchEvent(new Event("visibilitychange"));
    expect(load).toHaveBeenCalledTimes(1);
  });

  it("parar uma vez não impede a parada de outro polling", async () => {
    const primeiro = vi.fn(async (): Promise<void> => {});
    const segundo = vi.fn(async (): Promise<void> => {});
    const pararPrimeiro = startPolling(primeiro, 15_000);
    const pararSegundo = startPolling(segundo, 15_000);

    pararPrimeiro();
    await vi.advanceTimersByTimeAsync(15_000);
    expect(primeiro).toHaveBeenCalledTimes(1);
    expect(segundo).toHaveBeenCalledTimes(2);
    pararSegundo();
  });
});
