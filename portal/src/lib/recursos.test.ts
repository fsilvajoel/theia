import { describe, expect, it } from "vitest";

import type { ProductFeatures } from "./api/tipos";
import { portalItems, whatsappCommands, whatsappUrl } from "./recursos";

const OFF: ProductFeatures = {
  whatsapp_number: null,
  muse_url: null,
  challenges: false,
  rooms: false,
  retrospective: false,
  whatsapp_linking: false,
  web_notices: false,
  single_game: false,
  daily_goal: false,
  evening_summary: false,
  guilds: false,
  cards: false,
  nudge: false,
  battery: false,
  admin: false,
};

const ON: ProductFeatures = {
  ...OFF,
  challenges: true,
  rooms: true,
  retrospective: true,
  whatsapp_linking: true,
  web_notices: true,
  single_game: true,
  daily_goal: true,
  evening_summary: true,
};

const titles = (features: ProductFeatures): string[] =>
  [...portalItems(features), ...whatsappCommands(features)].map((item) => item.title);

describe("recursos", () => {
  it("desligado não aparece", () => {
    const shown = titles(OFF);
    for (const title of ["Desafio em grupo", "Bora junto", "DESAFIO", "META 5", "CARD"]) {
      expect(shown).not.toContain(title);
    }
  });

  it("ligado aparece com o caminho", () => {
    expect(titles(ON)).toEqual(
      expect.arrayContaining(["Desafio em grupo", "Bora junto", "Cartão do desafio", "DESAFIO", "META 5", "RESUMO 20:00", "SEM RESUMO"]),
    );
    expect(portalItems(ON).every((item) => item.href)).toBe(true);
  });

  it("sem número não há link do WhatsApp", () => {
    expect(whatsappUrl(null)).toBeNull();
    expect(whatsappUrl("5500900000000")).toBe("https://wa.me/5500900000000");
  });
});
