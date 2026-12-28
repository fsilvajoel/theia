import { describe, expect, it } from "vitest";

import { addDays, localDate, shortDate } from "./datas";

describe("datas", () => {
  it("usa o dia do aparelho, sem passar por UTC", () => {
    expect(localDate(new Date(2026, 11, 31, 23, 30))).toBe("2026-12-31");
  });

  it("soma dias na virada de mês e de ano", () => {
    expect(addDays("2026-12-31", 1)).toBe("2027-01-01");
    expect(addDays("2027-03-01", -1)).toBe("2027-02-28");
  });

  it("escreve dia e mês", () => {
    expect(shortDate("2027-01-08")).toBe("08/01");
  });
});
