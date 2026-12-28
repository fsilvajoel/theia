/** Contraste WCAG entre duas cores `#RRGGBB`. */
export function contrastRatio(one: string, other: string): number {
  const [light, dark] = [luminance(one), luminance(other)].sort((a, b) => b - a);
  return (light + 0.05) / (dark + 0.05);
}

function luminance(hex: string): number {
  const [red, green, blue] = [1, 3, 5].map((start) => {
    const channel = parseInt(hex.slice(start, start + 2), 16) / 255;
    return channel <= 0.04045
      ? channel / 12.92
      : ((channel + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * red + 0.7152 * green + 0.0722 * blue;
}

export type Tokens = Record<string, string>;

/** As cores dos dois blocos `:root` do CSS: o primeiro é o claro. */
export function readThemes(css: string): { claro: Tokens; escuro: Tokens } {
  const [claro, escuro] = [...css.matchAll(/:root\s*\{([^}]*)\}/g)].map(
    (block) =>
      Object.fromEntries(
        [...block[1].matchAll(/--([\w-]+):\s*(#[0-9a-fA-F]{6})/g)].map(
          (match) => [match[1], match[2]],
        ),
      ),
  );
  return { claro, escuro };
}
