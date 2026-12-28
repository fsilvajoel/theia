import type { Charge } from "../api/tipos";
import type { StatusTexts } from "../desafio/avisos";

export const DOCUMENT_INVALID = "Confira o CPF ou CNPJ.";

export const CHARGE_TEXTS: StatusTexts = {
  422: DOCUMENT_INVALID,
  503: "O pagamento não está disponível agora.",
};

/** A cobrança na tela; `expired` lembra que o Pix aberto venceu. */
export interface ChargeView {
  charge: Charge;
  expired: boolean;
}

/** `now` em milissegundos. */
export function nextView(
  previous: ChargeView | null,
  charge: Charge,
  now: number,
): ChargeView {
  if (charge.state !== "none") return { charge, expired: false };
  const before = previous?.charge;
  const justExpired =
    before?.state === "open" &&
    before.expires_at !== null &&
    Date.parse(before.expires_at) <= now;
  return { charge, expired: justExpired || (previous?.expired ?? false) };
}

/** Frase anunciada ao leitor de tela; vazia quando não há o que dizer. */
export function chargeNotice(view: ChargeView, checked: boolean): string {
  switch (view.charge.state) {
    case "paid":
      return "Pagamento recebido. Agradecemos! O desafio está liberado.";
    case "review":
      return "Seu pagamento está em conferência. Não é preciso pagar de novo.";
    case "open":
      return checked
        ? "O pagamento ainda não chegou. A conferência continua sozinha."
        : "Aguardando o pagamento.";
    case "none":
      return view.expired ? "Esse Pix venceu. Você pode gerar outro." : "";
  }
}

/** `R$ 29,90`, com espaço que não quebra linha. */
export function priceText(cents: number): string {
  return new Intl.NumberFormat("pt-BR", {
    style: "currency",
    currency: "BRL",
  }).format(cents / 100);
}

/** `29/12 às 14:30` no fuso do aparelho. */
export function expiryText(instant: string): string {
  const date = new Date(instant);
  const two = (value: number): string => String(value).padStart(2, "0");
  return `${two(date.getDate())}/${two(date.getMonth() + 1)} às ${two(date.getHours())}:${two(date.getMinutes())}`;
}

export function qrSource(base64: string): string {
  return `data:image/png;base64,${base64}`;
}
