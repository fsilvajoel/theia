import { ApiError } from "../api/erros";

/** Contratos de `/api/admin`, iguais aos campos do Python. */
export interface AdminPanel {
  cadeia: { modelos: string[]; origem: string; maximo: number };
  ritmo: { min_ms: number; max_ms: number; origem: string; limite_ms: number };
  parametros: AdminParameter[];
  modelos: {
    modelo: string;
    ultimo_sucesso_em: string | null;
    ultimo_erro_codigo: string | null;
    ultimo_erro_em: string | null;
  }[];
  historico: {
    em: string;
    autor: string;
    chave: string;
    valor_anterior: string | null;
    valor_novo: string | null;
  }[];
}

export interface AdminParameter {
  chave: string;
  /** `null`: sem valor, a função que depende dele fica parada. */
  valor: number | null;
  origem: string;
  minimo: number;
  maximo: number;
}

const LABELS: Readonly<Record<string, { title: string; help: string }>> = {
  "ia.cadeia_modelos": {
    title: "Cadeia de modelos de IA",
    help: "Um por linha, na ordem de tentativa.",
  },
  "whatsapp.ritmo_resposta": {
    title: "Ritmo de resposta no WhatsApp",
    help: "Tempo de “digitando…” antes de cada envio.",
  },
  "captura.ia_limite_diario": {
    title: "Extrações por IA por pessoa, por dia",
    help: "Acima disso, a pessoa recebe “não consegui entender”.",
  },
  "lembrete.intervalo_reduzido_minutos": {
    title: "Intervalo reduzido dos lembretes (minutos)",
    help: "Usado depois de lembretes sem resposta. Sem valor, segue o de 30 minutos.",
  },
  "lembrete.espacamento_recuperacao_minutos": {
    title: "Espaçamento de lembretes atrasados (minutos)",
    help: "Sem valor, lembretes atrasados não são recuperados.",
  },
};

export function labelFor(key: string): { title: string; help: string } {
  return LABELS[key] ?? { title: key, help: "" };
}

/** Uma linha por modelo; linhas vazias não contam. */
export function parseModels(typed: string): string[] {
  return typed
    .split("\n")
    .map((line) => line.trim())
    .filter((line) => line !== "");
}

/** Inteiro não negativo, ou `null`. */
export function parseInteger(typed: string): number | null {
  const trimmed = typed.trim();
  return /^\d{1,9}$/.test(trimmed) ? Number(trimmed) : null;
}

/** Faixa em milissegundos a partir dos segundos digitados (aceita vírgula). */
export function parsePace(
  min: string,
  max: string,
  limitMs: number,
): { min_ms: number; max_ms: number } | null {
  const toMs = (typed: string): number | null => {
    const trimmed = typed.trim().replace(",", ".");
    return /^\d{1,3}(\.\d{1,3})?$/.test(trimmed)
      ? Math.round(Number(trimmed) * 1000)
      : null;
  };
  const low = toMs(min);
  const high = toMs(max);
  if (low === null || high === null || low > high || high > limitMs) {
    return null;
  }
  return { min_ms: low, max_ms: high };
}

const MESSAGES: Readonly<Record<string, string>> = {
  codigo_invalido: "Código recusado. Espere o próximo e tente de novo.",
  muitas_tentativas: "Tentativas demais. Espere alguns minutos.",
  cadeia_invalida:
    "Use de 1 a 5 modelos no formato provedor/modelo, sem repetir.",
  ritmo_invalido: "Faixa fora do permitido.",
  parametro_invalido: "Valor fora do permitido.",
  sem_conexao: "Sem conexão agora.",
};

export function adminMessage(error: unknown): string {
  const code = error instanceof ApiError ? error.code : "";
  return MESSAGES[code] ?? "Não deu certo. Tente de novo.";
}

/** A sessão administrativa venceu: volta a pedir o código. */
export function needsCode(error: unknown): boolean {
  return error instanceof ApiError && error.code === "mfa_necessario";
}
