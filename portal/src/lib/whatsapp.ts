import { ApiError } from "./api/erros";
import type { LinkCode, WhatsappStatus } from "./api/tipos";

export type WhatsappView =
  | { kind: "linked"; suffix: string | null }
  | { kind: "idle" }
  /** `code` é nulo quando a página não tem o código que está valendo. */
  | { kind: "waiting_code"; code: LinkCode | null }
  | { kind: "waiting_phone" }
  | ({ kind: "waiting_web" } & LinkPair);

/** O par que a tela mostra; `expiresAt` identifica o código no servidor. */
export interface LinkPair {
  expiresAt: string;
  suffix: string | null;
  merges: boolean;
}

/**
 * O pedido deixou de ser o que o diálogo congelou ao abrir. Compara o texto do
 * instante, sem passar por `Date`, que perderia os microssegundos.
 */
export function pairChanged(shown: LinkPair, view: WhatsappView | null): boolean {
  return view?.kind !== "waiting_web" || view.expiresAt !== shown.expiresAt;
}

export const PAIR_CHANGED =
  "O pedido mudou. Confira o número antes de confirmar.";

function sameInstant(a: string, b: string): boolean {
  return Math.abs(Date.parse(a) - Date.parse(b)) < 1000;
}

/** O que a seção mostra, dado o estado no servidor e o código desta página. */
export function viewOf(
  status: WhatsappStatus,
  code: LinkCode | null,
): WhatsappView {
  if (status.linked) {
    return { kind: "linked", suffix: status.phone_suffix };
  }
  const { pending } = status;
  if (pending === null) {
    return { kind: "idle" };
  }
  switch (pending.state) {
    case "waiting_code": {
      // A validade identifica o código: outra aba pode ter gerado um novo.
      const current =
        code !== null && sameInstant(code.expires_at, pending.expires_at);
      return { kind: "waiting_code", code: current ? code : null };
    }
    case "waiting_phone":
      return { kind: "waiting_phone" };
    case "waiting_web":
      return {
        kind: "waiting_web",
        expiresAt: pending.expires_at,
        suffix: pending.phone_suffix,
        merges: pending.merges_accounts,
      };
  }
}

/** Estado logo após gerar o código, antes da próxima consulta. */
export function pendingFromCode(code: LinkCode): WhatsappStatus {
  return {
    linked: false,
    phone_suffix: null,
    pending: {
      state: "waiting_code",
      expires_at: code.expires_at,
      phone_suffix: null,
      merges_accounts: false,
    },
  };
}

export function actionErrorText(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.code === "whatsapp_ja_ligado") {
      return "O WhatsApp já está ligado.";
    }
    if (error.code === "nada_para_confirmar") {
      return "Esse pedido não vale mais. Gere outro código.";
    }
    if (error.code === "codigo_mudou") {
      return PAIR_CHANGED;
    }
    if (error.status === 429) {
      return "Muitos códigos em pouco tempo. Tente de novo mais tarde.";
    }
  }
  return "Não deu certo agora. Tente de novo.";
}

export function validUntil(expiresAt: string): string {
  const time = new Date(expiresAt).toLocaleTimeString("pt-BR", {
    hour: "2-digit",
    minute: "2-digit",
  });
  return `Vale até ${time}.`;
}

/** Texto para o leitor de tela quando o estado muda. */
export function announcement(view: WhatsappView): string {
  switch (view.kind) {
    case "linked":
      return "WhatsApp ligado.";
    case "waiting_code":
      return "Falta mandar a mensagem para a Tehia.";
    case "waiting_phone":
      return "A mensagem chegou. Agora responda 1 no WhatsApp.";
    case "waiting_web":
      return `Falta confirmar aqui o número terminado em ${view.suffix ?? ""}.`;
    case "idle":
      return "";
  }
}
