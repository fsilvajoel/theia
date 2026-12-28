"use client";

import { Aviso } from "@/components/desafio/comum";
import { useConsulta } from "@/components/desafio/use-consulta";
import { Progresso } from "@/components/progresso";
import { COLUMN, COLUMNS } from "@/components/ui/layout";
import { Skeleton } from "@/components/ui/skeleton";
import type { Game } from "@/lib/api/tipos";
import { todayText } from "@/lib/jogo";
import { pointsText, rhythmNotes } from "@/lib/ritmo";

import { DailyGoal } from "./daily-goal";
import { Historico } from "./historico";
import { Marcos } from "./marcos";

export function MeuJogo() {
  const { data, error, reload } = useConsulta<Game>("/jogo");

  return (
    <>
      {error ? <Aviso error={error} onRetry={() => void reload()} /> : null}
      {data === null ? (
        error ? null : (
          <Skeleton rows={3} height="h-32" />
        )
      ) : (
        <div className={COLUMNS}>
          <div className={COLUMN}>
            <Progresso
              activeDays={data.active_days}
              streak={data.streak}
              longestStreak={data.longest_streak}
            />
            <p className="text-muted-foreground">{todayText(data)}</p>
            {pointsText(data.points_today ?? 0) && (
              <p className="font-medium">{pointsText(data.points_today ?? 0)}</p>
            )}
            <DailyGoal points={data.points_today ?? 0} />
            {rhythmNotes(data).map((note) => (
              <p key={note}>{note}</p>
            ))}
            <p className="text-sm text-muted-foreground">
              {data.joker_available
                ? "Coringa da semana: disponível. Ele segura um dia parado."
                : "Coringa da semana: já usado. Volta na segunda."}
            </p>
            <Historico today={data.today} history={data.history} />
          </div>
          <div className={COLUMN}>
            <Marcos
              milestones={data.milestones}
              next={data.next_milestone}
              activeDays={data.active_days}
            />
          </div>
        </div>
      )}
    </>
  );
}
