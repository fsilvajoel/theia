import { describe, expect, it } from "vitest";

import { formatarHorario, lembretesDoDia, responder } from "./logica";
import type { Lembrete } from "./tipos";

function lembrete(
  id: string,
  horario: string,
  situacao: Lembrete["situacao"] = "pendente",
): Lembrete {
  return { id, titulo: `Lembrete ${id}`, horario, situacao };
}

describe("lembretesDoDia", () => {
  it("mantém só os do mesmo dia em São Paulo, mesmo com virada de dia no UTC", () => {
    // 2026-12-10T02:30:00Z é 2026-12-09 23:30 em São Paulo (UTC-3).
    const agora = new Date("2026-12-10T02:30:00.000Z");
    const ontemASerIncluido = lembrete("a", "2026-12-10T01:30:00.000Z"); // 09/12 22:30 SP
    const hojeEmUtcASerExcluido = lembrete("b", "2026-12-10T03:30:00.000Z"); // 10/12 00:30 SP
    const diaSeguinte = lembrete("c", "2026-12-11T12:00:00.000Z");

    expect(
      lembretesDoDia(
        [ontemASerIncluido, hojeEmUtcASerExcluido, diaSeguinte],
        agora,
      ),
    ).toEqual([ontemASerIncluido]);
  });

  it("usa a meia-noite de São Paulo como fronteira do dia", () => {
    // 03:00Z em São Paulo é exatamente 00:00 do dia 10/12.
    const agora = new Date("2026-12-10T03:00:00.000Z");
    const antesDaMeiaNoite = lembrete("a", "2026-12-10T02:59:00.000Z"); // 09/12 23:59 SP
    const naMeiaNoite = lembrete("b", "2026-12-10T03:00:00.000Z"); // 10/12 00:00 SP

    expect(lembretesDoDia([antesDaMeiaNoite, naMeiaNoite], agora)).toEqual([
      naMeiaNoite,
    ]);
  });

  it("ordena por horário crescente sem alterar a entrada", () => {
    const agora = new Date("2026-12-10T15:00:00.000Z"); // 12:00 SP
    const tarde = lembrete("c", "2026-12-10T20:00:00.000Z");
    const manha = lembrete("a", "2026-12-10T12:00:00.000Z");
    const meioDia = lembrete("b", "2026-12-10T15:00:00.000Z", "feito");
    const entrada: Lembrete[] = [tarde, manha, meioDia];

    expect(lembretesDoDia(entrada, agora)).toEqual([manha, meioDia, tarde]);
    expect(entrada).toEqual([tarde, manha, meioDia]);
  });
});

describe("responder", () => {
  const pendente = lembrete("1", "2026-12-10T12:00:00.000Z");

  it("'fiz' marca como feito em uma cópia", () => {
    const resultado = responder(pendente, "fiz");

    expect(resultado).toEqual({ ...pendente, situacao: "feito" });
    expect(resultado).not.toBe(pendente);
    expect(pendente.situacao).toBe("pendente");
  });

  it("'hoje_nao' marca como dispensado em uma cópia", () => {
    const resultado = responder(pendente, "hoje_nao");

    expect(resultado).toEqual({ ...pendente, situacao: "dispensado" });
    expect(resultado).not.toBe(pendente);
    expect(pendente.situacao).toBe("pendente");
  });

  it("'adiar' mantém pendente e soma 15 minutos em ISO 8601", () => {
    const resultado = responder(pendente, "adiar");

    expect(resultado).toEqual({
      ...pendente,
      situacao: "pendente",
      horario: "2026-12-10T12:15:00.000Z",
    });
    expect(resultado).not.toBe(pendente);
    expect(pendente.horario).toBe("2026-12-10T12:00:00.000Z");
  });

  it("'adiar' cruza a virada do dia ao somar 15 minutos", () => {
    const quaseMeiaNoite = lembrete("1", "2026-12-10T23:50:00.000Z");

    expect(responder(quaseMeiaNoite, "adiar").horario).toBe(
      "2026-12-11T00:05:00.000Z",
    );
  });

  it("lembrete já feito volta inalterado para qualquer resposta", () => {
    const feito = lembrete("1", "2026-12-10T12:00:00.000Z", "feito");

    expect(responder(feito, "fiz")).toEqual(feito);
    expect(responder(feito, "adiar")).toEqual(feito);
    expect(responder(feito, "hoje_nao")).toEqual(feito);
  });

  it("lembrete dispensado volta inalterado", () => {
    const dispensado = lembrete("1", "2026-12-10T12:00:00.000Z", "dispensado");

    expect(responder(dispensado, "fiz")).toEqual(dispensado);
    expect(responder(dispensado, "adiar")).toEqual(dispensado);
  });
});

describe("formatarHorario", () => {
  it("formata HH:mm em São Paulo a partir de UTC", () => {
    expect(formatarHorario("2026-12-10T15:04:00.000Z")).toBe("12:04");
    expect(formatarHorario("2026-12-10T02:30:00.000Z")).toBe("23:30");
    expect(formatarHorario("2026-12-10T03:00:00.000Z")).toBe("00:00");
  });

  it("formata HH:mm a partir de ISO com offset -03:00", () => {
    expect(formatarHorario("2026-12-10T09:05:00-03:00")).toBe("09:05");
  });
});
