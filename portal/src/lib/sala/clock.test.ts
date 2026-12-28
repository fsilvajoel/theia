import { afterEach, describe, expect, it, vi } from "vitest";

import {
  clockAnnouncement,
  formatRemaining,
  minuteKnot,
  remainingMs,
} from "./clock";

const ENDS = "2026-12-28T13:25:00Z";
const SERVER = "2026-12-28T13:10:30Z";

describe("relógio da sessão", () => {
  afterEach(() => {
    vi.useRealTimers();
  });

  it("conta a partir da hora do servidor", () => {
    expect(formatRemaining(remainingMs(ENDS, SERVER, 0))).toBe("14:30");
    expect(formatRemaining(remainingMs(ENDS, SERVER, 30_000))).toBe("14:00");
  });

  it("nunca fica negativo", () => {
    expect(remainingMs(ENDS, SERVER, 3_600_000)).toBe(0);
    expect(formatRemaining(remainingMs(ENDS, "2026-12-28T14:00:00Z", 0))).toBe(
      "00:00",
    );
  });

  it("ignora o relógio do aparelho", () => {
    vi.useFakeTimers();
    vi.setSystemTime(new Date("2026-12-28T14:10:30Z"));
    expect(formatRemaining(remainingMs(ENDS, SERVER, 0))).toBe("14:30");
  });

  it("arredonda para cima: só zera no fim", () => {
    expect(formatRemaining(1)).toBe("00:01");
    expect(formatRemaining(25 * 60_000)).toBe("25:00");
  });

  it("acende um nó por minuto, até os 25", () => {
    expect(minuteKnot(25 * 60_000)).toBe(0);
    expect(minuteKnot(24 * 60_000 + 1)).toBe(0);
    expect(minuteKnot(24 * 60_000)).toBe(1);
    expect(minuteKnot(1)).toBe(24);
    expect(minuteKnot(0)).toBe(25);
    expect(minuteKnot(26 * 60_000)).toBe(0);
  });

  it("anuncia só em três momentos", () => {
    expect(clockAnnouncement(6 * 60_000)).toBe("");
    expect(clockAnnouncement(5 * 60_000)).toBe("Faltam 5 minutos ou menos.");
    expect(clockAnnouncement(2 * 60_000)).toBe("Faltam 5 minutos ou menos.");
    expect(clockAnnouncement(60_000)).toBe("Falta 1 minuto ou menos.");
    expect(clockAnnouncement(0)).toBe("O tempo acabou.");
  });
});
