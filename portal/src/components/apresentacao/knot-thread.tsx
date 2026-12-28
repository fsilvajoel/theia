import type { ReactNode } from "react";

const STEP_MS = 140;

/**
 * Variação do fio da marca: ao abrir a página, os nós se amarram um a um até o
 * de hoje. Sem movimento para quem pede menos movimento. Decorativo; o dia é
 * dito em texto ao lado.
 */
export function KnotThread({
  day,
  duration,
}: {
  day: number;
  duration: number;
}): ReactNode {
  return (
    <div
      aria-hidden
      className="relative flex items-center justify-between px-2 py-3"
    >
      <span className="absolute inset-x-2 top-1/2 h-0.5 -translate-y-1/2 bg-border" />
      {Array.from({ length: duration }, (_, index) => (
        <span
          key={index}
          style={{ animationDelay: `${index * STEP_MS}ms` }}
          className={`relative rounded-full motion-safe:animate-in motion-safe:fade-in motion-safe:zoom-in-0 motion-safe:fill-mode-backwards motion-safe:duration-500 ${
            index + 1 === day
              ? "size-7 bg-chart-2 ring-6 ring-chart-2/30"
              : index + 1 < day
                ? "size-4 bg-primary"
                : "size-4 border-2 border-muted-foreground/50 bg-card"
          }`}
        />
      ))}
    </div>
  );
}
