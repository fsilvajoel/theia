"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useRef, useState, type ReactNode } from "react";

import {
  Aviso,
  PANEL,
  TEXT_LINK,
  TOUCH,
  useAction,
  useTapGuard,
} from "@/components/desafio/comum";
import { useConsulta } from "@/components/desafio/use-consulta";
import { useScreen } from "@/components/navegacao";
import { Button } from "@/components/ui/button";
import { PAGE, PageHeader } from "@/components/ui/layout";
import { Skeleton } from "@/components/ui/skeleton";
import { api } from "@/lib/api/cliente";
import type { LiveRoom, RoomMode, RoomView, Topic } from "@/lib/api/tipos";
import {
  isAlone,
  leaveRoom,
  modeChoice,
  MODES,
  roomNotice,
} from "@/lib/sala/room";

import { FinalQuestion } from "./final-question";
import { Presence } from "./presence";
import { RoomClock } from "./room-clock";

export function RoomScreen(): ReactNode {
  const { id } = useParams<{ id: string }>();
  return <Room key={id} id={id} />;
}

function ModePicker({
  topic,
  mode,
  onChange,
}: {
  topic: Topic;
  mode: RoomMode;
  onChange: (mode: RoomMode) => void;
}): ReactNode {
  return (
    <fieldset className="flex flex-col gap-2">
      <legend className="mb-2 font-medium">Como aparecer</legend>
      {MODES.map((value) => (
        <label
          key={value}
          className={`${PANEL} flex min-h-14 cursor-pointer items-center gap-3 has-checked:ring-2 has-checked:ring-primary`}
        >
          <input
            type="radio"
            name="modo"
            value={value}
            checked={mode === value}
            onChange={() => onChange(value)}
            className="size-5 shrink-0 accent-primary"
          />
          <span className="min-w-0">{modeChoice(value, topic)}</span>
        </label>
      ))}
    </fieldset>
  );
}

function Room({ id }: { id: string }): ReactNode {
  const router = useRouter();
  const screen = useScreen();
  const path = `/desafios/${id}/sala`;
  const { data, error, reload, change } = useConsulta<RoomView>(path);
  const entering = useAction();
  const leaving = useAction();
  const guard = useTapGuard();
  const [mode, setMode] = useState<RoomMode>("neutro");
  const [notice, setNotice] = useState<string | null>(null);
  const [wasIn, setWasIn] = useState(false);
  const inside = useRef<HTMLHeadingElement>(null);
  const justEntered = useRef(false);

  const amIn = data?.room?.am_in ?? false;
  if (amIn && !wasIn) setWasIn(true);

  // O botão de entrar some: o foco acompanha a pessoa para dentro da sessão.
  useEffect(() => {
    if (amIn && justEntered.current) {
      justEntered.current = false;
      inside.current?.focus();
    }
  }, [amIn]);

  function enter(): void {
    setNotice(null);
    void entering.run(async () => {
      try {
        justEntered.current = true;
        await change({ apply: (v) => v, revert: (v) => v }, () =>
          api<RoomView>(`${path}/entrar`, { method: "POST", body: { mode } }),
        );
      } catch (caught) {
        justEntered.current = false;
        const refusal = roomNotice(caught);
        if (refusal === null) throw caught;
        setNotice(refusal);
      }
      await reload();
    });
  }

  function leave(room: LiveRoom): void {
    void leaving.run(async () => {
      const here = screen();
      const outcome = await leaveRoom(() =>
        api<void>(`/salas/${room.id}/sair`, { method: "POST" }),
      );
      // Saiu por vontade própria: não há pergunta para receber o foco.
      setWasIn(false);
      await reload();
      if (outcome === "left" && here()) router.replace(`/desafios/${id}`);
    });
  }

  const header = (
    <PageHeader
      title="Bora junto"
      back={{ href: `/desafios/${id}`, label: "Desafio" }}
    />
  );

  if (data === null) {
    return (
      <main className={PAGE}>
        {/* Sem sala (flag desligada ou desafio alheio), o nome dela não aparece. */}
        {error?.status === 404 ? (
          <PageHeader title="Sessão" back={{ href: "/", label: "Juntos" }} />
        ) : (
          header
        )}
        {error?.status === 404 ? (
          <div className="flex flex-col items-start gap-2">
            <p>Essa sessão não está disponível.</p>
            <Link href="/" className={TEXT_LINK}>
              Voltar para Juntos
            </Link>
          </div>
        ) : error ? (
          <Aviso error={error} onRetry={() => void reload()} />
        ) : (
          <Skeleton rows={2} height="h-40" />
        )}
      </main>
    );
  }

  const { room, topic, running, pending, server_now } = data;

  return (
    <main className={PAGE}>
      {header}
      {error ? <Aviso error={error} onRetry={() => void reload()} /> : null}

      {room ? (
        <section className="flex flex-col gap-4">
          <h2
            ref={inside}
            tabIndex={-1}
            className="rounded-lg text-center text-xl outline-none focus-visible:ring-3 focus-visible:ring-ring"
          >
            {room.am_in ? "Sessão em andamento" : "Já começou, dá para entrar"}
          </h2>
          <RoomClock
            key={room.id}
            endsAt={room.ends_at}
            serverNow={server_now}
            onEnd={() => void reload()}
          />
          {isAlone(room) ? (
            <p className="text-center">
              Você começou. Quem chegar entra com você.
            </p>
          ) : null}
          <div className={PANEL}>
            <Presence people={room.people} topic={topic} />
          </div>
          {room.am_in ? (
            <Button
              variant="outline"
              className={`${TOUCH} data-disabled:opacity-50`}
              disabled={leaving.busy}
              focusableWhenDisabled
              onClick={() => guard(() => leave(room))}
            >
              Sair
            </Button>
          ) : null}
          {leaving.feedback}
        </section>
      ) : null}

      <FinalQuestion
        challengeId={id}
        pending={pending}
        reload={reload}
        takeFocus={wasIn && !amIn}
      />

      {running && !room?.am_in ? (
        <section className="flex flex-col gap-3">
          <ModePicker topic={topic} mode={mode} onChange={setMode} />
          <p className="text-sm text-muted-foreground">
            {room
              ? "Todos terminam juntos, no fim do relógio."
              : "São 25 minutos. Quem chegar pode entrar."}
          </p>
          <Button
            size="lg"
            className="data-disabled:opacity-50"
            disabled={entering.busy}
            focusableWhenDisabled
            onClick={() => guard(enter)}
          >
            Bora junto
          </Button>
        </section>
      ) : !running && !room && !pending ? (
        <p className="text-muted-foreground">
          Esse desafio não está em andamento agora.
        </p>
      ) : null}
      {notice ? (
        <p role="alert" className="text-sm text-destructive">
          {notice}
        </p>
      ) : null}
      {entering.feedback}
    </main>
  );
}
