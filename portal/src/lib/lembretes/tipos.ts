/** Resposta do usuário a um lembrete (1 = fiz, 2 = adiar 15 min, 3 = hoje não). */
export type RespostaLembrete = "fiz" | "adiar" | "hoje_nao";

export type SituacaoLembrete = "pendente" | "feito" | "dispensado";

export interface Lembrete {
  readonly id: string;
  readonly titulo: string;
  /** Instante ISO 8601 com fuso. */
  readonly horario: string;
  readonly situacao: SituacaoLembrete;
}
