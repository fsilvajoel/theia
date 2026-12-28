"use client";

import { useEffect, useRef, useState, type ReactNode } from "react";

import {
  PANEL,
  TOUCH,
  useAction,
  useTapGuard,
  useToday,
} from "@/components/desafio/comum";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api/cliente";
import { groupGain } from "@/lib/desafio/juntos";
import type {
  CompletionResult,
  PendingQuestion,
  RoomAnswer,
  RoomAnswerResult,
} from "@/lib/api/tipos";
import { ANSWERS, roomNotice } from "@/lib/sala/room";

interface Saved {
  sessionId: string;
  markDay: string | null;
}

/**
 * A pergunta particular do fim e o "Marcar o dia" que vem depois. Fica sempre
 * montada: a resposta guardada continua na tela quando `pending` some.
 */
export function FinalQuestion({
  challengeId,
  pending,
  reload,
  takeFocus,
}: {
  challengeId: string;
  pending: PendingQuestion | null;
  reload: () => Promise<void>;
  /** A sessão acabou diante da pessoa: o foco vem para a pergunta. */
  takeFocus: boolean;
}): ReactNode {
  const answering = useAction();
  const marking = useAction();
  const today = useToday();
  const guard = useTapGuard();
  const [saved, setSaved] = useState<Saved | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [marked, setMarked] = useState(false);
  const question = useRef<HTMLHeadingElement>(null);
  const done = useRef<HTMLHeadingElement>(null);

  const open =
    pending !== null && pending.session_id !== saved?.sessionId
      ? pending
      : null;
  const openId = open?.session_id;

  useEffect(() => {
    if (takeFocus && openId && document.activeElement === document.body) {
      question.current?.focus();
    }
  }, [takeFocus, openId]);

  // Os botões da pergunta somem ao responder: o foco vai para a confirmação.
  useEffect(() => {
    if (saved) done.current?.focus();
  }, [saved]);

  function answer(sessionId: string, value: RoomAnswer): void {
    setNotice(null);
    void answering.run(async () => {
      try {
        const result = await api<RoomAnswerResult>(
          `/salas/${sessionId}/resposta`,
          { method: "POST", body: { answer: value } },
        );
        setSaved({ sessionId, markDay: result.mark_day });
        setMarked(false);
        await reload();
        return result;
      } catch (error) {
        const refusal = roomNotice(error);
        await reload();
        if (refusal === null) throw error;
        setNotice(refusal);
      }
    });
  }

  function mark(day: string): void {
    void marking.run(async () => {
      const result = await api<CompletionResult>(
        `/desafios/${challengeId}/marcar`,
        { method: "POST", body: { day } },
      );
      setMarked(true);
      return result;
    }, groupGain(day, today));
  }

  const markDay = saved?.markDay ?? null;

  return (
    <>
      {open ? (
        <section className={`${PANEL} flex flex-col gap-3`}>
          <h2
            ref={question}
            tabIndex={-1}
            className="rounded-lg text-xl outline-none focus-visible:ring-3 focus-visible:ring-ring"
          >
            Como foi a sessão?
          </h2>
          <p className="text-sm text-muted-foreground">
            Só você vê a resposta.
          </p>
          <div className="grid grid-cols-3 gap-2">
            {ANSWERS.map(({ answer: value, label }) => (
              <Button
                key={value}
                variant="outline"
                className="min-h-14 px-1 data-disabled:opacity-50"
                disabled={answering.busy}
                focusableWhenDisabled
                onClick={() => guard(() => answer(open.session_id, value))}
              >
                {label}
              </Button>
            ))}
          </div>
        </section>
      ) : null}
      {notice ? (
        <p role="alert" className="text-sm text-destructive">
          {notice}
        </p>
      ) : null}
      {answering.feedback}
      {saved ? (
        <section className={`${PANEL} flex flex-col gap-3`}>
          <h2
            ref={done}
            tabIndex={-1}
            className="rounded-lg text-xl outline-none focus-visible:ring-3 focus-visible:ring-ring"
          >
            Resposta guardada
          </h2>
          <p className="text-sm text-muted-foreground">Só você vê.</p>
          {markDay ? (
            <Button
              className={`${TOUCH} data-disabled:opacity-50`}
              disabled={marking.busy || marked}
              focusableWhenDisabled
              onClick={() => guard(() => mark(markDay))}
            >
              {marked ? "✓ Dia marcado" : "Marcar o dia"}
            </Button>
          ) : null}
          <p role="status" className="sr-only">
            {marked ? "Dia marcado" : ""}
          </p>
          {marking.feedback}
        </section>
      ) : null}
      {/* Uma comemoração só: "Marcar o dia" troca a do "Fiz". */}
      {marked ? marking.festa : answering.festa}
    </>
  );
}
