import type { BoardRow } from "@/lib/api/tipos";

import { PANEL } from "./comum";

export function Placar({
  rows,
  title = "Placar",
  id = "placar",
}: {
  rows: BoardRow[];
  title?: string;
  id?: string;
}) {
  // Quem ainda não marcou não aparece para os outros.
  const visible = rows.filter((row) => row.is_me || row.points > 0);

  return (
    <section aria-labelledby={id} className={PANEL}>
      <h2 id={id} className="text-lg">
        {title}
      </h2>
      <ol className="mt-2 flex flex-col gap-1">
        {visible.map((row) => (
          <li
            key={row.nickname}
            className={`flex min-h-11 items-center gap-3 rounded-lg px-2 ${
              row.is_me ? "bg-secondary text-secondary-foreground" : ""
            }`}
          >
            <span className="w-6 tabular-nums">
              {row.position === null ? "" : `${row.position}.`}
            </span>
            <span className="min-w-0 flex-1 py-1 font-medium">
              {row.nickname}
              {row.is_me ? " (você)" : ""}
            </span>
            <span className="font-heading text-lg tabular-nums">
              {row.points}
              <span className="sr-only">
                {row.points === 1 ? " dia" : " dias"}
              </span>
            </span>
          </li>
        ))}
      </ol>
    </section>
  );
}
