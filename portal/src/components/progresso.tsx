import type { ReactNode } from "react";

import type { Progress } from "@/lib/api/tipos";

/** Dias ativos em destaque; a sequência é bônus, menor, ao lado. */
export function Progresso({ progress }: { progress: Progress }): ReactNode {
  const { active_days: days, streak } = progress;
  return (
    <section
      aria-label="Seu progresso"
      className="flex items-center justify-between gap-3 rounded-2xl bg-primary p-4 min-[360px]:gap-4 min-[360px]:p-5 text-primary-foreground"
    >
      <p className="flex items-center gap-3">
        <span className="font-heading text-6xl leading-none whitespace-nowrap tabular-nums">
          {days}
        </span>
        <span className="text-base leading-tight font-medium">
          {days === 1 ? "dia ativo" : "dias ativos"}
        </span>
      </p>
      <p className="border-l border-primary-foreground/30 pl-4 text-center text-sm">
        <span className="block font-heading text-2xl whitespace-nowrap tabular-nums">
          {streak}
        </span>
        em sequência
      </p>
    </section>
  );
}
