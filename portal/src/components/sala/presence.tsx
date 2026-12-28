import type { ReactNode } from "react";

import type { RoomPerson, Topic } from "@/lib/api/tipos";
import { presenceText } from "@/lib/sala/room";

/** Só quem está na sessão. Quem não está nunca aparece. */
export function Presence({
  people,
  topic,
}: {
  people: readonly RoomPerson[];
  topic: Topic;
}): ReactNode {
  return (
    <ul aria-label="Quem está" className="flex flex-col gap-2">
      {people.map((person) => (
        <li key={person.nickname} className="flex items-center gap-2">
          <span
            aria-hidden
            className="size-2 shrink-0 rounded-full bg-chart-2"
          />
          <span className="min-w-0 wrap-anywhere">
            {presenceText(person, topic)}
          </span>
        </li>
      ))}
    </ul>
  );
}
