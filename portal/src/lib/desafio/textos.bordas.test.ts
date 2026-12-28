import { describe, expect, it } from "vitest";

import type { Duration, Topic } from "../api/tipos";

import { challengeName, feedText } from "./textos";

const ASSUNTOS: readonly [Topic, string, string][] = [
  ["estudos", "Estudos", "estudou"],
  ["leitura", "Leitura", "leu"],
  ["idiomas", "Idiomas", "praticou um idioma"],
  ["projeto", "Projeto", "avançou no projeto"],
  ["criacao", "Criação", "criou algo"],
];

describe("textos do desafio (bordas)", () => {
  it.each(ASSUNTOS)("nome do desafio de %s", (topic, nome) => {
    const duracao: Duration = 7;
    expect(challengeName(topic, "ana", duracao)).toBe(
      `${nome} · ana · 7 dias`,
    );
  });

  it.each(ASSUNTOS)("registro de %s no mesmo dia", (topic, _nome, verbo) => {
    expect(feedText(topic, "ana", "2027-01-01", "2027-01-01")).toBe(
      `ana ${verbo} hoje`,
    );
  });

  it.each(ASSUNTOS)("registro de %s de ontem", (topic, _nome, verbo) => {
    expect(feedText(topic, "ana", "2026-12-31", "2027-01-01")).toBe(
      `ana ${verbo} ontem`,
    );
  });

  it("registro da véspera de ano novo conta como ontem na virada", () => {
    expect(feedText("leitura", "ana", "2026-12-31", "2027-01-01")).toBe(
      "ana leu ontem",
    );
  });

  it("registro de dias antes da virada mostra o mês do registro", () => {
    expect(feedText("projeto", "ana", "2026-12-30", "2027-01-02")).toBe(
      "ana avançou no projeto em 30/12",
    );
  });

  it("registro no próprio dia da virada é hoje", () => {
    expect(feedText("estudos", "ana", "2027-01-01", "2027-01-01")).toBe(
      "ana estudou hoje",
    );
  });

  it("dia com zero à esquerda é mantido na data", () => {
    expect(feedText("criacao", "ana", "2027-01-05", "2027-01-07")).toBe(
      "ana criou algo em 05/01",
    );
  });
});
