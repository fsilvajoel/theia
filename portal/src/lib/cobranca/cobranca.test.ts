import { describe, expect, it } from "vitest";

import type { Charge } from "../api/tipos";
import {
  chargeNotice,
  expiryText,
  nextView,
  priceText,
  qrSource,
} from "./cobranca";

const none: Charge = {
  state: "none",
  amount_cents: 2990,
  copy_paste: null,
  qr_png_base64: null,
  expires_at: null,
};
const open: Charge = {
  ...none,
  state: "open",
  expires_at: "2026-12-29T12:00:00Z",
};
const before = Date.parse("2026-12-29T11:00:00Z");
const after = Date.parse("2026-12-29T13:00:00Z");

describe("nextView", () => {
  it("marca o Pix aberto que venceu e mantém a marca", () => {
    const expired = nextView({ charge: open, expired: false }, none, after);
    expect(expired.expired).toBe(true);
    expect(nextView(expired, none, after).expired).toBe(true);
    expect(nextView(expired, open, after).expired).toBe(false);
  });

  it("não chama de vencido o que sumiu antes do prazo", () => {
    expect(nextView(null, none, after).expired).toBe(false);
    expect(
      nextView({ charge: open, expired: false }, none, before).expired,
    ).toBe(false);
  });
});

describe("chargeNotice", () => {
  it("diz o que aconteceu em cada estado", () => {
    const view = (charge: Charge) => ({ charge, expired: false });
    expect(chargeNotice(view(none), false)).toBe("");
    expect(chargeNotice({ charge: none, expired: true }, false)).toContain(
      "venceu",
    );
    expect(chargeNotice(view(open), false)).toBe("Aguardando o pagamento.");
    expect(chargeNotice(view(open), true)).toContain("ainda não chegou");
    expect(chargeNotice(view({ ...none, state: "paid" }), false)).toContain(
      "recebido",
    );
    expect(chargeNotice(view({ ...none, state: "review" }), false)).toContain(
      "Não é preciso pagar de novo",
    );
  });
});

describe("textos", () => {
  it("formata preço, validade e QR", () => {
    expect(priceText(2990)).toBe("R$\u00a029,90");
    expect(expiryText(new Date(2026, 11, 29, 9, 5).toISOString())).toBe(
      "29/12 às 09:05",
    );
    expect(qrSource("abc")).toBe("data:image/png;base64,abc");
  });
});
