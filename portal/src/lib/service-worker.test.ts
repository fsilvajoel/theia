import { readFileSync } from "node:fs";
import { runInNewContext } from "node:vm";

import { beforeEach, describe, expect, it, vi } from "vitest";

const source = readFileSync(
  new URL("../../public/sw.js", import.meta.url),
  "utf8",
);

interface FakeEvent {
  request?: { mode: string; url: string };
  waitUntil: (work: Promise<unknown>) => void;
  respondWith: (answer: Promise<unknown>) => void;
}

const OFFLINE = { page: "offline" };
const cache = { add: vi.fn(), put: vi.fn(), addAll: vi.fn() };
const caches = {
  open: vi.fn(async () => cache),
  match: vi.fn(async () => OFFLINE),
  keys: vi.fn(async () => ["velho", "tehia-offline-v1"]),
  delete: vi.fn(async () => true),
};
const fetch = vi.fn();
const listeners: Record<string, (event: FakeEvent) => void> = {};

async function emit(
  type: string,
  request?: FakeEvent["request"],
): Promise<unknown> {
  let answer: Promise<unknown> | undefined;
  let work: Promise<unknown> | undefined;
  listeners[type]({
    request,
    waitUntil: (value) => (work = value),
    respondWith: (value) => (answer = value),
  });
  await work;
  return answer;
}

beforeEach(() => {
  vi.clearAllMocks();
  runInNewContext(source, {
    self: {
      addEventListener: (type: string, listener: (event: FakeEvent) => void) =>
        (listeners[type] = listener),
    },
    caches,
    fetch,
  });
});

describe("service worker", () => {
  it("guarda só a tela de sem internet ao instalar", async () => {
    await emit("install");
    expect(cache.add).toHaveBeenCalledExactlyOnceWith("/offline.html");
    expect(cache.addAll).not.toHaveBeenCalled();
  });

  it("apaga caches antigos ao ativar", async () => {
    await emit("activate");
    expect(caches.delete).toHaveBeenCalledExactlyOnceWith("velho");
  });

  it.each(["cors", "same-origin", "no-cors"])(
    "não intercepta pedido %s, como os de /api",
    async (mode) => {
      expect(await emit("fetch", { mode, url: "/api/eu" })).toBeUndefined();
      expect(fetch).not.toHaveBeenCalled();
    },
  );

  it("abre páginas pela rede sem guardar", async () => {
    fetch.mockResolvedValue({ page: "conta" });
    const answer = await emit("fetch", { mode: "navigate", url: "/conta" });
    expect(await answer).toEqual({ page: "conta" });
    expect(cache.put).not.toHaveBeenCalled();
    expect(cache.add).not.toHaveBeenCalled();
  });

  it("mostra a tela de sem internet quando a rede falha", async () => {
    fetch.mockRejectedValue(new TypeError("offline"));
    const answer = await emit("fetch", { mode: "navigate", url: "/conta" });
    expect(await answer).toBe(OFFLINE);
  });
});
