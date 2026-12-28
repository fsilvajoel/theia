"use client";

import { useEffect, useRef, useState, type ReactNode } from "react";

import {
  clockAnnouncement,
  formatRemaining,
  minuteKnot,
  remainingMs,
  SESSION_MINUTES,
} from "@/lib/sala/clock";

interface Anchor {
  serverNow: string;
  receivedAt: number;
}

/** Quanto falta, contado a partir da última resposta do servidor. */
function useRemaining(endsAt: string, serverNow: string): number {
  const [left, setLeft] = useState(() => remainingMs(endsAt, serverNow, 0));
  // Guardado em ref: voltar à tela não recomeça a conta de uma resposta velha.
  const anchor = useRef<Anchor | null>(null);

  useEffect(() => {
    if (anchor.current?.serverNow !== serverNow) {
      anchor.current = { serverNow, receivedAt: performance.now() };
    }
    const { receivedAt } = anchor.current;
    const tick = (): void =>
      setLeft(remainingMs(endsAt, serverNow, performance.now() - receivedAt));
    const timer = setInterval(tick, 250);
    return () => clearInterval(timer);
  }, [endsAt, serverNow]);

  return left;
}

const SIZE = 240;
const CENTER = SIZE / 2;
const RADIUS = 108;

/** O fio da marca em roda: um nó por minuto. */
function Knots({ passed }: { passed: number }): ReactNode {
  return (
    <svg
      aria-hidden
      viewBox={`0 0 ${SIZE} ${SIZE}`}
      className="absolute inset-0 size-full"
    >
      <circle
        cx={CENTER}
        cy={CENTER}
        r={RADIUS}
        className="fill-none stroke-border"
        strokeWidth={2}
      />
      {Array.from({ length: SESSION_MINUTES }, (_, index) => {
        const angle = (index / SESSION_MINUTES) * 2 * Math.PI - Math.PI / 2;
        const current = index === passed;
        return (
          <circle
            key={index}
            cx={(CENTER + RADIUS * Math.cos(angle)).toFixed(2)}
            cy={(CENTER + RADIUS * Math.sin(angle)).toFixed(2)}
            r={current ? 9 : 5}
            strokeWidth={1.5}
            className={
              current
                ? "fill-chart-2 motion-safe:animate-pulse"
                : index < passed
                  ? "fill-primary"
                  : "fill-card stroke-muted-foreground/60"
            }
          />
        );
      })}
    </svg>
  );
}

export function RoomClock({
  endsAt,
  serverNow,
  onEnd,
}: {
  endsAt: string;
  serverNow: string;
  /** Chamado quando zera, para buscar a pergunta final sem esperar a consulta. */
  onEnd: () => void;
}): ReactNode {
  const left = useRemaining(endsAt, serverNow);
  const over = left === 0;
  const end = useRef(onEnd);

  useEffect(() => {
    end.current = onEnd;
  }, [onEnd]);

  useEffect(() => {
    if (over) end.current();
  }, [over]);

  return (
    <div className="relative mx-auto aspect-square w-full max-w-64">
      <Knots passed={minuteKnot(left)} />
      {/* `timer` não é anunciado a cada troca; os marcos vão pelo status. */}
      <div
        role="timer"
        aria-label="Tempo restante"
        className="absolute inset-0 flex flex-col items-center justify-center"
      >
        <span className="font-heading text-6xl font-extrabold tabular-nums">
          {formatRemaining(left)}
        </span>
      </div>
      <p role="status" className="sr-only">
        {clockAnnouncement(left)}
      </p>
    </div>
  );
}
