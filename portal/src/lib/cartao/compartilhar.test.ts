import { describe, expect, it } from "vitest";

import { canShareFile, isShareCancel } from "./compartilhar";

const FILE = new File(["png"], "cartao.png", { type: "image/png" });
const share = async (): Promise<void> => {};

describe("compartilhar arquivo", () => {
  it("só com share e canShare aceitando o arquivo", () => {
    expect(canShareFile({ share, canShare: () => true }, FILE)).toBe(true);
    expect(canShareFile({ share, canShare: () => false }, FILE)).toBe(false);
    expect(canShareFile({ share }, FILE)).toBe(false);
    expect(canShareFile({ canShare: () => true }, FILE)).toBe(false);
  });

  it("reconhece o cancelamento", () => {
    expect(isShareCancel(new DOMException("x", "AbortError"))).toBe(true);
    expect(isShareCancel(new DOMException("x", "NotAllowedError"))).toBe(false);
    expect(isShareCancel(null)).toBe(false);
  });
});
