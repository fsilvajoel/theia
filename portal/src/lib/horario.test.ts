import { describe, expect, it } from "vitest";

import { dueFrom, dueLabel, timeHint } from "./horario";

const now = new Date(2026, 11, 28, 12, 0);
const at = (day: number, hour: number, minute = 0): string =>
  new Date(2026, 11, day, hour, minute).toISOString();

describe("horário escolhido", () => {
  it("sem horário não manda nada", () => {
    expect(dueFrom("", now)).toBeUndefined();
  });

  it("hora que ainda não passou é hoje; a que passou é amanhã", () => {
    expect(dueFrom("14:00", now)).toBe(at(28, 14));
    expect(dueFrom("12:00", now)).toBe(at(28, 12));
    expect(dueFrom("08:30", now)).toBe(at(29, 8, 30));
  });
});

describe("horário na lista", () => {
  it("mostra a hora, com o dia quando não é hoje", () => {
    expect(dueLabel(at(28, 14), now)).toEqual({ text: "14:00", state: null });
    expect(dueLabel(at(29, 8), now).text).toBe("amanhã, 08:00");
    expect(dueLabel(at(31, 8), now).text).toBe("31/12, 08:00");
  });

  it("destaca o que é agora e o que passou", () => {
    expect(dueLabel(at(28, 12, 5), now).state).toBe("agora");
    expect(dueLabel(at(28, 11, 30), now).state).toBe("agora");
    expect(dueLabel(at(28, 11, 29), now).state).toBe("passou");
    expect(dueLabel(at(28, 12, 6), now).state).toBeNull();
  });
});

describe("recado depois de anotar com horário", () => {
  it("convida a ligar o número ou os avisos, ou não diz nada", () => {
    expect(timeHint({ linked: false, on: false })).toBe("link");
    expect(timeHint({ linked: true, on: false })).toBe("turn-on");
    expect(timeHint({ linked: true, on: true })).toBeNull();
  });
});
