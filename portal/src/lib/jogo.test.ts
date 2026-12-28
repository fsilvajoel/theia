import { describe, expect, it } from "vitest";

import { addDays } from "./desafio/datas";
import {
  dayLabel,
  HISTORY_DAYS,
  historyGrid,
  historyText,
  milestoneText,
  nextMilestoneText,
  todayText,
} from "./jogo";

const TODAY = "2026-12-28"; // segunda-feira

describe("grade do histórico", () => {
  const first = addDays(TODAY, 1 - HISTORY_DAYS);
  const weeks = historyGrid(TODAY, [first, TODAY, addDays(first, -1)]);
  const days = weeks.flat().filter((cell) => cell !== null);

  it("cobre 84 dias em semanas inteiras, em ordem", () => {
    expect(weeks.every((week) => week.length === 7)).toBe(true);
    expect(days).toHaveLength(84);
    expect(days[0].date).toBe(first);
    expect(days[83].date).toBe(TODAY);
  });

  it("alinha cada data à coluna do dia da semana", () => {
    expect(weeks.at(-1)?.[1]?.date).toBe(TODAY);
    expect(weeks.at(-1)?.slice(2)).toEqual([null, null, null, null, null]);
    expect(weeks[0].slice(0, 2)).toEqual([null, null]);
    expect(weeks[0][2]?.date).toBe(first);
  });

  it("marca só os dias ativos do período", () => {
    expect(days.filter((day) => day.active).map((day) => day.date)).toEqual([
      first,
      TODAY,
    ]);
    expect(historyText(weeks)).toBe("2 dias ativos neste período.");
    expect(historyText(historyGrid(TODAY, []))).toBe(
      "Seus dias ativos aparecem aqui.",
    );
  });
});

describe("textos", () => {
  it("descreve cada dia sem falar em falha", () => {
    const day = { date: TODAY, active: false, isToday: false };
    expect(dayLabel(day)).toBe("28/12: sem registro");
    expect(dayLabel({ ...day, isToday: true })).toBe(
      "Hoje, 28/12: ainda em aberto",
    );
    expect(dayLabel({ ...day, active: true })).toBe("28/12: dia ativo");
  });

  it("fala de hoje sem cobrar", () => {
    expect(todayText({ active_today: true, active_days: 3 })).toContain(
      "Hoje já conta",
    );
    expect(todayText({ active_today: false, active_days: 0 })).toContain(
      "quando você quiser",
    );
    expect(todayText({ active_today: false, active_days: 3 })).toContain(
      "continua seu",
    );
  });

  it("diz quando o marco veio ou quanto falta", () => {
    const pending = { days: 7, reached: false, reached_on: null };
    expect(milestoneText(pending, 6)).toBe("Falta 1 dia ativo");
    expect(milestoneText(pending, 2)).toBe("Faltam 5 dias ativos");
    expect(
      milestoneText({ days: 7, reached: true, reached_on: "2026-12-05" }, 9),
    ).toBe("Conquistado em 05/12/2026");
    expect(milestoneText({ ...pending, reached: true }, 9)).toBe("Conquistado");
  });

  it("anuncia o próximo marco", () => {
    expect(nextMilestoneText(30, 12)).toBe(
      "Próximo marco: 30 dias ativos. Faltam 18 dias ativos.",
    );
    expect(nextMilestoneText(null, 400)).toBe(
      "Você já passou por todos os marcos.",
    );
  });
});
