import { Check, Flag } from "lucide-react";

import { PANEL } from "@/components/desafio/comum";
import type { Milestone } from "@/lib/api/tipos";
import { activeDaysText, milestoneText, nextMilestoneText } from "@/lib/jogo";

export function Marcos({
  milestones,
  next,
  activeDays,
}: {
  milestones: Milestone[];
  next: number | null;
  activeDays: number;
}) {
  return (
    <section aria-labelledby="marcos" className={`${PANEL} flex flex-col gap-3`}>
      <h2 id="marcos" className="text-xl">
        Marcos
      </h2>
      <p className="font-medium">{nextMilestoneText(next, activeDays)}</p>
      {next === null ? null : (
        <progress
          aria-label="Dias ativos em relação ao próximo marco"
          value={Math.min(activeDays, next)}
          max={next}
          className="h-3 w-full appearance-none overflow-hidden rounded-full [&::-moz-progress-bar]:bg-primary [&::-webkit-progress-bar]:bg-secondary [&::-webkit-progress-value]:bg-primary"
        />
      )}
      <ul className="flex flex-col gap-2">
        {milestones.map((milestone) => (
          <li key={milestone.days} className="flex items-center gap-3">
            <span
              aria-hidden
              className={`flex size-9 shrink-0 items-center justify-center rounded-full ${
                milestone.reached
                  ? "bg-primary text-primary-foreground"
                  : "border border-dashed border-muted-foreground text-muted-foreground"
              }`}
            >
              {milestone.reached ? (
                <Check className="size-5" />
              ) : (
                <Flag className="size-4" />
              )}
            </span>
            <p className="min-w-0">
              <span className="block font-medium">
                {activeDaysText(milestone.days)}
              </span>
              <span className="block text-sm text-muted-foreground">
                {milestoneText(milestone, activeDays)}
              </span>
            </p>
          </li>
        ))}
      </ul>
    </section>
  );
}
