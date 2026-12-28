import { readFileSync } from "node:fs";

import { describe, expect, it } from "vitest";

import { contrastRatio, readThemes } from "./contraste";

const css = readFileSync(new URL("../app/globals.css", import.meta.url), "utf8");

/** Texto e fundo que aparecem juntos nas telas. */
const PAIRS: readonly [string, string][] = [
  ["foreground", "background"],
  ["foreground", "card"],
  ["muted-foreground", "background"],
  ["muted-foreground", "card"],
  ["muted-foreground", "secondary"],
  ["primary", "background"],
  ["primary", "card"],
  ["primary-foreground", "primary"],
  ["secondary-foreground", "secondary"],
  ["destructive", "background"],
  ["destructive", "card"],
  ["primary-foreground", "destructive"],
];

describe("contrastRatio", () => {
  it("vai de 1 a 21", () => {
    expect(contrastRatio("#000000", "#FFFFFF")).toBeCloseTo(21, 5);
    expect(contrastRatio("#1E6F6A", "#1E6F6A")).toBeCloseTo(1, 5);
  });
});

describe.each(Object.entries(readThemes(css)))("tema %s", (_, tokens) => {
  it.each(PAIRS)("%s sobre %s passa em AA", (text, ground) => {
    expect(contrastRatio(tokens[text], tokens[ground])).toBeGreaterThanOrEqual(
      4.5,
    );
  });
});
