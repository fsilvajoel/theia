import type { Lembrete, RespostaLembrete } from "./tipos";

const FUSO = "America/Sao_Paulo" as const;

/** Chave `AAAA-MM-DD` do instante no fuso de São Paulo; `null` se inválido. */
function chaveDoDia(instante: Date): string | null {
  if (Number.isNaN(instante.getTime())) {
    return null;
  }
  const partes = new Intl.DateTimeFormat("en-CA", {
    timeZone: FUSO,
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).formatToParts(instante);
  let ano = "";
  let mes = "";
  let dia = "";
  for (const parte of partes) {
    if (parte.type === "year") {
      ano = parte.value;
    } else if (parte.type === "month") {
      mes = parte.value;
    } else if (parte.type === "day") {
      dia = parte.value;
    }
  }
  return `${ano}-${mes}-${dia}`;
}

/** Lembretes do mesmo dia de `agora` em São Paulo, por horário crescente. */
export function lembretesDoDia(
  lembretes: readonly Lembrete[],
  agora: Date,
): Lembrete[] {
  const diaDeAgora = chaveDoDia(agora);
  if (diaDeAgora === null) {
    return [];
  }
  return lembretes
    .filter(
      (lembrete) => chaveDoDia(new Date(lembrete.horario)) === diaDeAgora,
    )
    .sort(
      (a, b) => new Date(a.horario).getTime() - new Date(b.horario).getTime(),
    );
}

/** Aplica a resposta do usuário; lembrete não pendente volta inalterado. */
export function responder(
  lembrete: Lembrete,
  resposta: RespostaLembrete,
): Lembrete {
  if (lembrete.situacao !== "pendente") {
    return { ...lembrete };
  }
  switch (resposta) {
    case "fiz":
      return { ...lembrete, situacao: "feito" };
    case "hoje_nao":
      return { ...lembrete, situacao: "dispensado" };
    case "adiar": {
      const novoHorario = new Date(
        new Date(lembrete.horario).getTime() + 15 * 60 * 1000,
      ).toISOString();
      return { ...lembrete, situacao: "pendente", horario: novoHorario };
    }
  }
}

/** Horário `HH:mm` do instante ISO 8601 em São Paulo. */
export function formatarHorario(horarioIso: string): string {
  return new Intl.DateTimeFormat("pt-BR", {
    timeZone: FUSO,
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  }).format(new Date(horarioIso));
}
