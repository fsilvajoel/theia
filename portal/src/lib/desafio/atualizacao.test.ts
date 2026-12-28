import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { startPolling } from "./atualizacao";

class FakeDocument extends EventTarget {
  visibilityState: "visible" | "hidden" = "visible";
}

describe("startPolling", () => {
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

  it("não consulta com a aba escondida nem empilha chamadas", async () => {
    const stuck = vi.fn(() => new Promise<void>(() => {}));
    const stopStuck = startPolling(stuck, 15_000);
    await vi.advanceTimersByTimeAsync(45_000);
    expect(stuck).toHaveBeenCalledTimes(1);
    stopStuck();

    page.visibilityState = "hidden";
    const load = vi.fn(async () => {});
    const stop = startPolling(load, 15_000);
    await vi.advanceTimersByTimeAsync(60_000);
    expect(load).toHaveBeenCalledTimes(0);

    page.visibilityState = "visible";
    page.dispatchEvent(new Event("visibilitychange"));
    expect(load).toHaveBeenCalledTimes(1);
    stop();
  });
});
