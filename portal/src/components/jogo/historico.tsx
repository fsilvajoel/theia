import { Check } from "lucide-react";

import { PANEL } from "@/components/desafio/comum";
import { dayLabel, historyGrid, historyText, type DayCell } from "@/lib/jogo";

const WEEKDAYS = [
  "Domingo",
  "Segunda",
  "Terça",
  "Quarta",
  "Quinta",
  "Sexta",
  "Sábado",
];

/** Dia ativo tem cor e ✓; a cor sozinha não diz nada. */
function Day({ cell }: { cell: DayCell }) {
  return (
    <span
      title={dayLabel(cell)}
      className={`flex h-10 flex-col items-center justify-center rounded-lg border text-[min(0.75rem,3.5vw)] leading-none tabular-nums ${
        cell.active
          ? "border-primary bg-primary font-bold text-primary-foreground"
          : "border-border text-muted-foreground"
      } ${cell.isToday ? "ring-2 ring-foreground ring-offset-1 ring-offset-card" : ""}`}
    >
      <span aria-hidden>{Number(cell.date.slice(8))}</span>
      {cell.active ? <Check aria-hidden className="size-3.5" /> : null}
      <span className="sr-only">{dayLabel(cell)}</span>
    </span>
  );
}

export function Historico({
  today,
  history,
}: {
  today: string;
  history: string[];
}) {
  const weeks = historyGrid(today, history);

  return (
    <section aria-labelledby="historico" className={`${PANEL} flex flex-col gap-2`}>
      <h2 id="historico" className="text-xl">
        Últimas 12 semanas
      </h2>
      <p className="text-sm text-muted-foreground">{historyText(weeks)}</p>
      <table className="w-full table-fixed border-separate border-spacing-1">
        <caption className="sr-only">
          Seus dias ativos nas últimas 12 semanas
        </caption>
        <thead>
          <tr>
            {WEEKDAYS.map((name) => (
              <th
                key={name}
                scope="col"
                className="text-[min(0.75rem,3.5vw)] font-medium text-muted-foreground"
              >
                <span aria-hidden>{name[0]}</span>
                <span className="sr-only">{name}</span>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {weeks.map((week, index) => (
            <tr key={index}>
              {week.map((cell, column) => (
                <td key={column} className="p-0">
                  {cell ? <Day cell={cell} /> : null}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      <p className="text-sm text-muted-foreground">
        ✓ marca um dia ativo. O contorno forte é hoje.
      </p>
    </section>
  );
}
