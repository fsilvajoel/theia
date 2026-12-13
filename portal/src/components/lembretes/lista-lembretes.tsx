"use client";

import type { Lembrete, RespostaLembrete } from "@/lib/lembretes/tipos";

import { CartaoLembrete } from "./cartao-lembrete";

export function ListaLembretes({
  itens,
  onResponder,
}: {
  itens: ReadonlyArray<{ lembrete: Lembrete; horario: string }>;
  onResponder: (id: string, resposta: RespostaLembrete) => void;
}) {
  return (
    <section className="flex flex-col gap-4">
      <h2 className="text-lg font-medium text-foreground">
        Seus lembretes de hoje
      </h2>
      {itens.length === 0 ? (
        <p className="text-sm text-muted-foreground">
          Nenhum lembrete por aqui por enquanto. Quando algo chegar, aparece
          nesta lista, sem pressa.
        </p>
      ) : (
        <ul className="flex flex-col gap-3">
          {itens.map(({ lembrete, horario }) => (
            <li key={lembrete.id}>
              <CartaoLembrete
                lembrete={lembrete}
                horario={horario}
                onResponder={onResponder}
              />
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
