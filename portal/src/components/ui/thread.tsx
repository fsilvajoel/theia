import type { ReactNode } from "react";

/**
 * O fio da marca: um nó por dia do desafio. O nó de hoje é maior e coral.
 * Decorativo; o número do dia é dito em texto ao lado.
 */
export function Thread({
  day,
  duration,
}: {
  day: number;
  duration: number;
}): ReactNode {
  return (
    <div aria-hidden className="relative flex justify-between px-1 py-1.5">
      <span className="absolute inset-x-1 top-1/2 h-0.5 -translate-y-1/2 bg-border" />
      {Array.from({ length: duration }, (_, index) => (
        <span
          key={index}
          className={`relative size-2 rounded-full ${
            index + 1 === day
              ? "scale-175 bg-chart-2 ring-2 ring-chart-2/30"
              : index + 1 < day
                ? "bg-primary"
                : "border border-muted-foreground/50 bg-card"
          }`}
        />
      ))}
    </div>
  );
}
