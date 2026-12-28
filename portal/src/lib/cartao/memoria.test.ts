import { describe, expect, it, vi } from "vitest";

import { CardMemory } from "./memoria";

describe("CardMemory", () => {
  it("não repete o que já buscou ou está buscando", async () => {
    const memory = new CardMemory<string>(vi.fn());
    const fetcher = vi.fn(async () => "a");
    const [first, second] = await Promise.all([
      memory.load("k", fetcher),
      memory.load("k", fetcher),
    ]);
    expect([first, second, await memory.load("k", fetcher)]).toEqual([
      "a",
      "a",
      "a",
    ]);
    expect(fetcher).toHaveBeenCalledTimes(1);
  });

  it("libera o que guardou ao descartar", async () => {
    const release = vi.fn();
    const memory = new CardMemory<string>(release);
    await memory.load("k", async () => "a");
    memory.clear();
    expect(release.mock.calls.map(([value]) => value)).toEqual(["a"]);
    expect(memory.get("k")).toBeUndefined();
  });

  it("descarta e libera a resposta que chega depois do descarte", async () => {
    const release = vi.fn();
    const memory = new CardMemory<string>(release);
    let answer: (value: string) => void = () => {};
    const old = memory.load(
      "k",
      () => new Promise<string>((resolve) => (answer = resolve)),
    );
    memory.clear();
    const fresh = memory.load("k", async () => "nova");
    answer("velha");
    expect(await old).toBeNull();
    expect(await fresh).toBe("nova");
    expect(memory.get("k")).toBe("nova");
    expect(release).toHaveBeenCalledWith("velha");
  });

  it("busca de novo depois de uma falha", async () => {
    const memory = new CardMemory<string>(vi.fn());
    await expect(
      memory.load("k", async () => {
        throw new Error("falhou");
      }),
    ).rejects.toThrow("falhou");
    expect(await memory.load("k", async () => "a")).toBe("a");
  });
});
