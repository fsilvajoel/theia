import type { ReactNode } from "react";

/** Dias ativos em destaque; os dias seguidos são bônus, menores, embaixo. */
export function Progresso({
  activeDays,
  streak,
  longestStreak,
}: {
  activeDays: number;
  streak: number;
  longestStreak: number;
}): ReactNode {
  return (
    <section
      aria-label="Seu progresso"
      className="flex flex-col gap-4 rounded-3xl bg-primary p-5 text-primary-foreground"
    >
      <p className="flex flex-wrap items-center gap-x-3 gap-y-1">
        <span className="font-heading text-7xl leading-none whitespace-nowrap tabular-nums">
          {activeDays}
        </span>
        <span className="text-lg leading-tight font-medium">
          {activeDays === 1 ? "dia ativo" : "dias ativos"}
        </span>
      </p>
      <dl className="grid grid-cols-2 gap-3 border-t border-primary-foreground/30 pt-3 text-sm">
        <Streak label="Dias seguidos" days={streak} />
        <Streak label="Recorde de dias seguidos" days={longestStreak} />
      </dl>
    </section>
  );
}

function Streak({ label, days }: { label: string; days: number }): ReactNode {
  return (
    <div className="flex flex-col">
      <dt>{label}</dt>
      <dd className="font-heading text-2xl whitespace-nowrap tabular-nums">
        {days} <span className="text-sm">{days === 1 ? "dia" : "dias"}</span>
      </dd>
    </div>
  );
}
