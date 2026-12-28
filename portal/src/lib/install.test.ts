import { describe, expect, it } from "vitest";

import { installOffer, isIos } from "./install";

const base = {
  standalone: false,
  dismissed: false,
  canPrompt: false,
  ios: false,
};

describe("installOffer", () => {
  it("usa o pedido do navegador quando existe", () => {
    expect(installOffer({ ...base, canPrompt: true })).toBe("prompt");
  });

  it("ensina o caminho no iPhone", () => {
    expect(installOffer({ ...base, ios: true })).toBe("ios");
  });

  it("não oferece sem um jeito de instalar", () => {
    expect(installOffer(base)).toBeNull();
  });

  it.each(["standalone", "dismissed"] as const)("não insiste: %s", (flag) => {
    expect(
      installOffer({ ...base, canPrompt: true, ios: true, [flag]: true }),
    ).toBeNull();
  });
});

describe("isIos", () => {
  it.each([
    ["Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X)", 5, true],
    ["Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)", 5, true],
    ["Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)", 0, false],
    ["Mozilla/5.0 (Linux; Android 15)", 5, false],
  ])("%s com %i toques", (agent, touches, expected) => {
    expect(isIos(agent, touches)).toBe(expected);
  });
});
