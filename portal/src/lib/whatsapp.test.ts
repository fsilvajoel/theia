import { describe, expect, it } from "vitest";

import { ApiError } from "./api/erros";
import type { LinkCode, PendingLink, WhatsappStatus } from "./api/tipos";
import {
  actionErrorText,
  announcement,
  pairChanged,
  pendingFromCode,
  validUntil,
  viewOf,
} from "./whatsapp";

const EXPIRES = "2026-12-28T17:10:00+00:00";
const CODE: LinkCode = {
  code: "ABCD2345",
  message: "LIGAR ABCD2345",
  whatsapp_url: "https://wa.me/5500000000000?text=LIGAR%20ABCD2345",
  expires_at: EXPIRES,
};

function pending(change: Partial<PendingLink>): WhatsappStatus {
  return {
    linked: false,
    phone_suffix: null,
    pending: {
      state: "waiting_code",
      expires_at: EXPIRES,
      phone_suffix: null,
      merges_accounts: false,
      ...change,
    },
  };
}

describe("viewOf", () => {
  it("mostra o número ligado, mesmo com código guardado", () => {
    expect(
      viewOf({ linked: true, phone_suffix: "1234", pending: null }, CODE),
    ).toEqual({ kind: "linked", suffix: "1234" });
  });

  it("sem pendência oferece pedir o código e esquece o antigo", () => {
    expect(
      viewOf({ linked: false, phone_suffix: null, pending: null }, CODE),
    ).toEqual({ kind: "idle" });
  });

  it("mostra o código desta página enquanto a mensagem não chega", () => {
    expect(viewOf(pending({}), CODE)).toEqual({
      kind: "waiting_code",
      code: CODE,
    });
  });

  it("não mostra código depois de recarregar", () => {
    expect(viewOf(pending({}), null)).toEqual({
      kind: "waiting_code",
      code: null,
    });
  });

  it("descarta o código substituído por outro em outra aba", () => {
    const newer = pending({ expires_at: "2026-12-28T17:12:00+00:00" });
    expect(viewOf(newer, CODE)).toEqual({ kind: "waiting_code", code: null });
  });

  it("aceita o mesmo instante escrito de outro jeito", () => {
    const same = pending({ expires_at: "2026-12-28T17:10:00.000Z" });
    expect(viewOf(same, CODE)).toEqual({ kind: "waiting_code", code: CODE });
  });

  it("espera a resposta no WhatsApp", () => {
    expect(viewOf(pending({ state: "waiting_phone" }), CODE)).toEqual({
      kind: "waiting_phone",
    });
  });

  it("pede a confirmação com o final do número e o aviso de junção", () => {
    const status = pending({
      state: "waiting_web",
      phone_suffix: "1234",
      merges_accounts: true,
    });
    expect(viewOf(status, null)).toEqual({
      kind: "waiting_web",
      expiresAt: EXPIRES,
      suffix: "1234",
      merges: true,
    });
  });
});

describe("pairChanged", () => {
  const shown = {
    expiresAt: "2026-12-28T17:10:00.123456Z",
    suffix: "1234",
    merges: false,
  };
  const now = (expires_at: string): WhatsappStatus =>
    pending({ state: "waiting_web", expires_at, phone_suffix: "1234" });

  it("mantém o diálogo enquanto o código é o mesmo", () => {
    expect(pairChanged(shown, viewOf(now(shown.expiresAt), null))).toBe(false);
  });

  it("percebe outro código, mesmo um microssegundo depois", () => {
    const other = now("2026-12-28T17:10:00.123457Z");
    expect(pairChanged(shown, viewOf(other, null))).toBe(true);
  });

  it("percebe que não há mais o que confirmar", () => {
    expect(pairChanged(shown, viewOf(pending({}), null))).toBe(true);
    expect(pairChanged(shown, null)).toBe(true);
  });
});

describe("pendingFromCode", () => {
  it("vira a pendência que espera a mensagem", () => {
    expect(viewOf(pendingFromCode(CODE), CODE)).toEqual({
      kind: "waiting_code",
      code: CODE,
    });
  });
});

describe("actionErrorText", () => {
  it.each([
    [new ApiError(409, "whatsapp_ja_ligado"), "já está ligado"],
    [new ApiError(429, "muitas_tentativas"), "Muitos códigos"],
    [new ApiError(409, "nada_para_confirmar"), "não vale mais"],
    [new ApiError(409, "codigo_mudou"), "O pedido mudou"],
    [new ApiError(0, "sem_conexao"), "Não deu"],
    [new Error("x"), "Não deu"],
  ])("explica %s", (error, part) => {
    expect(actionErrorText(error)).toContain(part);
  });
});

describe("validUntil", () => {
  it("mostra a hora do aparelho", () => {
    const at = new Date(2026, 11, 28, 14, 5).toISOString();
    expect(validUntil(at)).toBe("Vale até 14:05.");
  });
});

describe("announcement", () => {
  it("diz o que falta em cada espera", () => {
    expect(announcement({ kind: "waiting_phone" })).toContain("responda 1");
    expect(
      announcement({
        kind: "waiting_web",
        expiresAt: EXPIRES,
        suffix: "1234",
        merges: false,
      }),
    ).toContain("1234");
  });

  it("fica quieto sem pendência", () => {
    expect(announcement({ kind: "idle" })).toBe("");
  });
});
