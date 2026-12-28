"use client";

import { Button } from "@/components/ui/button";
import type { FeedItem, Topic } from "@/lib/api/tipos";
import { feedText } from "@/lib/desafio/textos";

import { PANEL, useAction } from "./comum";

type OnClap = (markId: string, on: boolean) => Promise<void>;

function Item({
  item,
  text,
  mine,
  onClap,
}: {
  item: FeedItem;
  text: string;
  mine: boolean;
  onClap: OnClap;
}) {
  const { busy, run, feedback } = useAction();

  return (
    <li className="border-t border-border py-2 first:border-t-0">
      <div className="flex min-h-11 items-center justify-between gap-3">
        <p className="min-w-0 break-words">{text}</p>
        {mine ? (
          item.claps > 0 ? (
            <p className="shrink-0 px-3 tabular-nums">
              <span aria-hidden>👏 </span>
              {item.claps}
              <span className="sr-only">
                {item.claps === 1 ? " palma" : " palmas"}
              </span>
            </p>
          ) : null
        ) : (
          <Button
            variant={item.clapped_by_me ? "secondary" : "outline"}
            className="min-h-11 min-w-16 rounded-full text-base tabular-nums"
            aria-pressed={item.clapped_by_me}
            aria-label={`Aplaudir: ${text}. ${item.claps} até agora`}
            // Uma marcação recém-tocada ainda não tem id do servidor.
            disabled={busy || item.id.startsWith("local:")}
            onClick={() =>
              void run(() => onClap(item.id, !item.clapped_by_me))
            }
          >
            <span aria-hidden>👏 {item.claps > 0 ? item.claps : ""}</span>
          </Button>
        )}
      </div>
      {feedback}
    </li>
  );
}

export function Feed({
  items,
  topic,
  today,
  me,
  onClap,
}: {
  items: FeedItem[];
  topic: Topic;
  today: string;
  me: string | null;
  onClap: OnClap;
}) {
  return (
    <section aria-labelledby="novidades" className={PANEL}>
      <h2 id="novidades" className="text-lg">
        Novidades do grupo
      </h2>
      {items.length === 0 ? (
        <p className="mt-2 text-muted-foreground">
          As marcações aparecem aqui.
        </p>
      ) : (
        <ul className="mt-2">
          {items.map((item) => (
            <Item
              key={item.id}
              item={item}
              text={feedText(topic, item.nickname, item.day, today)}
              mine={item.nickname === me}
              onClap={onClap}
            />
          ))}
        </ul>
      )}
    </section>
  );
}
