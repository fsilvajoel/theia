import type { ApiError } from "../api/erros";

export const CLOSED_TEXTS: Readonly<Record<string, string>> = {
  lotado: "Esse grupo já está completo. Que tal criar o seu?",
  entrada_encerrada:
    "A entrada desse desafio já fechou. Que tal criar o seu?",
};

const REPEAT_TEXTS: Readonly<Record<string, string>> = {
  nao_encerrado: "Espere o desafio terminar para repetir.",
  ja_repetido: "A próxima rodada desse desafio já foi criada.",
};

/** Passa com o tempo: diferente das outras recusas, vale tentar de novo. */
const PENDING_TEXTS: Readonly<Record<string, string>> = {
  aguardando_liberacao:
    "Esse desafio ainda está sendo liberado. Tente de novo mais tarde.",
};

export const INVALID_START =
  "Escolha uma data de início entre hoje e os próximos 30 dias.";

export const NEXT_ROUND_GONE =
  "Não encontramos a próxima rodada. Peça o link a quem organiza.";

/** Texto próprio de uma tela para um status HTTP. */
export type StatusTexts = Readonly<Partial<Record<number, string>>>;

export function errorText(error: ApiError, texts: StatusTexts = {}): string {
  if (error.code === "sem_conexao") return "Sem conexão agora.";
  if (error.code === "dia_invalido") return "Esse dia já não pode ser marcado.";
  const known =
    CLOSED_TEXTS[error.code] ??
    REPEAT_TEXTS[error.code] ??
    PENDING_TEXTS[error.code] ??
    texts[error.status];
  if (known) return known;
  if (error.status === 404) return "Isso não está mais disponível.";
  if (error.status === 429) return "Muitos toques seguidos. Espere um pouco.";
  return "Não deu certo agora.";
}

/** Falso quando repetir o mesmo pedido nunca daria certo. */
export function canRetry(error: ApiError): boolean {
  return (
    error.code !== "dia_invalido" &&
    !(error.code in CLOSED_TEXTS) &&
    !(error.code in REPEAT_TEXTS) &&
    error.status !== 404 &&
    error.status !== 422
  );
}

export type CreateProblem = "talvez_criado" | "data_invalida" | "outro";

/**
 * Sem resposta, com erro do servidor ou com resposta ilegível, o desafio pode
 * ter sido criado. Nos demais campos só há opções fixas: 422 é a data.
 */
export function createProblem(error: ApiError): CreateProblem {
  if (error.status === 422) return "data_invalida";
  const unknown =
    error.status === 0 || error.status < 300 || error.status >= 500;
  return unknown ? "talvez_criado" : "outro";
}
