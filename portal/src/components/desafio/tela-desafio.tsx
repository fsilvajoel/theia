"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import {
  useCallback,
  useEffect,
  useRef,
  useState,
  type FormEvent,
} from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  COLUMN,
  COLUMNS,
  PAGE,
  PAGE_WIDE,
  PageHeader,
} from "@/components/ui/layout";
import { Skeleton } from "@/components/ui/skeleton";
import { Thread } from "@/components/ui/thread";
import { CartaoDesafio } from "@/components/cartao/cartao-desafio";
import { useScreen } from "@/components/navegacao";
import { RoomEntry } from "@/components/sala/room-entry";
import { api } from "@/lib/api/cliente";
import type { ApiError } from "@/lib/api/erros";
import type {
  ChallengeCard,
  ChallengeView,
  CompletionResult,
} from "@/lib/api/tipos";
import { INVALID_START, NEXT_ROUND_GONE } from "@/lib/desafio/avisos";
import { addDays } from "@/lib/desafio/datas";
import {
  markedOn,
  myNickname,
  withClap,
  withMark,
} from "@/lib/desafio/marcacao";
import { canMarkToday } from "@/lib/desafio/periodo";
import { nextRound } from "@/lib/desafio/rodada";
import { challengeName, markLabel } from "@/lib/desafio/textos";
import { redirectIfExpired } from "@/lib/sessao";

import { isRunning, phaseText } from "./cartao";
import {
  Aviso,
  BotaoMarcar,
  NaoEncontrado,
  PANEL,
  PRIMARY_LINK,
  TEXT_LINK,
  TOUCH,
  useAction,
  useTapGuard,
} from "./comum";
import { Conduzir, Confirmacao } from "./conduzir";
import { Convite } from "./convite";
import { Feed } from "./feed";
import { Placar } from "./placar";
import { asApiError, useConsulta } from "./use-consulta";

type Change = ReturnType<typeof useConsulta<ChallengeView>>["change"];

export function TelaDesafio() {
  const { id } = useParams<{ id: string }>();
  return <Desafio key={id} id={id} />;
}

function Total({ total, goal }: { total: number; goal: number | null }) {
  return (
    <div className="flex flex-col gap-2">
      <p className="font-heading text-2xl font-extrabold">
        <span aria-hidden>🔥 </span>
        {goal === null
          ? `Grupo: ${total} dias ativos`
          : `Grupo: ${total} de ${goal} dias`}
      </p>
      {goal === null ? null : (
        <progress
          aria-label="Dias ativos do grupo em relação à meta"
          value={Math.min(total, goal)}
          max={goal}
          className="h-3 w-full appearance-none overflow-hidden rounded-full [&::-moz-progress-bar]:bg-primary [&::-webkit-progress-bar]:bg-secondary [&::-webkit-progress-value]:bg-primary"
        />
      )}
    </div>
  );
}

function Marcar({ view, change }: { view: ChallengeView; change: Change }) {
  const { busy, run, feedback, festa } = useAction();
  const { card, today } = view;
  const yesterday = addDays(today, -1);
  const markedYesterday = markedOn(view, yesterday);
  const guard = useTapGuard();

  function set(day: string, on: boolean): void {
    void run(() =>
      change(
        {
          apply: (current) => withMark(current, day, on),
          revert: (current) => withMark(current, day, !on),
        },
        () =>
          api<CompletionResult>(
            `/desafios/${card.id}/${on ? "marcar" : "desmarcar"}`,
            { method: "POST", body: { day } },
          ),
      ),
    );
  }

  return (
    <div className="flex flex-col gap-1">
      {canMarkToday(card) ? (
        <BotaoMarcar
          marked={card.marked_today}
          label={markLabel(card.topic)}
          className="min-h-14 text-lg"
          busy={busy}
          onToggle={() => set(today, !card.marked_today)}
        />
      ) : null}
      {markedYesterday || view.can_mark_yesterday ? (
        <Button
          variant="link"
          className={`${TEXT_LINK} self-start data-disabled:opacity-50`}
          disabled={busy}
          focusableWhenDisabled
          onClick={() => guard(() => set(yesterday, !markedYesterday))}
        >
          {markedYesterday ? "Desfazer ontem" : "Marcar ontem"}
        </Button>
      ) : null}
      {feedback}
      {festa}
    </div>
  );
}

/** Próxima rodada: ver, para quem já está nela; entrar, para os demais. */
function Proxima({
  challengeId,
  nextId,
}: {
  challengeId: string;
  nextId: string;
}) {
  const router = useRouter();
  const screen = useScreen();
  const mine = useConsulta<ChallengeCard[]>("/desafios");
  const { busy, run, feedback } = useAction({ 404: NEXT_ROUND_GONE });
  const action = nextRound(nextId, mine.data, mine.error !== null);

  function join(): void {
    void run(async () => {
      const here = screen();
      const next = await api<{ id: string }>(
        `/desafios/${challengeId}/proxima`,
        { method: "POST" },
      );
      if (here()) router.push(`/desafios/${next.id}`);
    });
  }

  return (
    <>
      {action === "carregando" ? (
        <p className="text-muted-foreground">Carregando…</p>
      ) : action === "ver" ? (
        <Link href={`/desafios/${nextId}`} className={PRIMARY_LINK}>
          Ver a próxima rodada
        </Link>
      ) : (
        <Button className={TOUCH} disabled={busy} onClick={join}>
          Entrar na próxima rodada
        </Button>
      )}
      {feedback}
    </>
  );
}

function Fim({
  view,
  reload,
}: {
  view: ChallengeView;
  reload: () => Promise<void>;
}) {
  const router = useRouter();
  const screen = useScreen();
  const [startsOn, setStartsOn] = useState(view.today);
  const { busy, run, feedback } = useAction({ 422: INVALID_START });

  function repeat(event: FormEvent): void {
    event.preventDefault();
    void run(async () => {
      const here = screen();
      try {
        const next = await api<{ id: string }>(
          `/desafios/${view.card.id}/repetir`,
          { method: "POST", body: { starts_on: startsOn } },
        );
        if (here()) router.push(`/desafios/${next.id}`);
      } catch (caught) {
        // Já repetido em outro aparelho: a releitura traz a próxima rodada.
        if (asApiError(caught).code === "ja_repetido") await reload();
        throw caught;
      }
    });
  }

  return (
    <section className={`${PANEL} flex flex-col gap-3`}>
      <p className="font-heading text-2xl font-extrabold">
        {view.group_total === null
          ? "Desafio encerrado. Vocês fizeram isso juntos."
          : `Juntos, vocês somaram ${view.group_total} dias ativos.`}
      </p>
      {view.next_id !== null ? (
        <Proxima challengeId={view.card.id} nextId={view.next_id} />
      ) : view.is_owner ? (
        <form onSubmit={repeat} className="flex flex-col gap-2">
          <label htmlFor="proximo-inicio" className="font-medium">
            Início da próxima rodada
          </label>
          <Input
            id="proximo-inicio"
            type="date"
            required
            min={view.today}
            max={addDays(view.today, 30)}
            value={startsOn}
            onChange={(event) => setStartsOn(event.target.value)}
          />
          <Button type="submit" className={TOUCH} disabled={busy}>
            Repetir desafio
          </Button>
        </form>
      ) : null}
      {feedback}
    </section>
  );
}

/** Link do convite, só para o dono. */
function useInvite(path: string, enabled: boolean) {
  const screen = useScreen();
  const [url, setUrl] = useState<string | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const version = useRef(0);

  const load = useCallback(async (): Promise<void> => {
    const startedAt = ++version.current;
    const here = screen();
    const stale = (): boolean => !here() || startedAt !== version.current;
    try {
      const invite = await api<{ url: string }>(path);
      if (stale()) return;
      setUrl(invite.url);
      setError(null);
    } catch (caught) {
      if (stale() || redirectIfExpired(caught)) return;
      setError(asApiError(caught));
    }
  }, [path, screen]);

  useEffect(() => {
    if (enabled) void Promise.resolve().then(load);
  }, [enabled, load]);

  /** Depois de uma escrita: descarta a leitura em voo. */
  const replace = useCallback((fresh: string | null): void => {
    version.current += 1;
    setUrl(fresh);
  }, []);

  return { url, error, load, replace };
}

function Desafio({ id }: { id: string }) {
  const router = useRouter();
  const screen = useScreen();
  const path = `/desafios/${id}`;
  const { data, error, reload, change } = useConsulta<ChallengeView>(path);
  const entryOpen =
    data !== null &&
    ["aguardando", "em_breve", "aberto"].includes(data.card.phase);
  // Antes da liberação o link não serve: o convidado veria a entrada fechada.
  const linkOpen = entryOpen && data.card.phase !== "aguardando";
  const invite = useInvite(`${path}/convite`, linkOpen && data.is_owner);

  if (data === null) {
    return (
      <main className={PAGE}>
        {error?.status === 404 ? (
          <NaoEncontrado />
        ) : error ? (
          <Aviso error={error} onRetry={() => void reload()} />
        ) : (
          <Skeleton rows={3} height="h-24" />
        )}
      </main>
    );
  }

  const { card } = data;
  const me = myNickname(data);

  async function rotate(): Promise<void> {
    const fresh = await api<{ url: string }>(`${path}/convite/trocar`, {
      method: "POST",
    });
    invite.replace(fresh.url);
  }

  async function remove(nickname: string): Promise<void> {
    await api<void>(`${path}/remover`, {
      method: "POST",
      body: { nickname },
    });
    // Remover troca o link.
    invite.replace(null);
    await Promise.all([reload(), linkOpen ? invite.load() : null]);
  }

  async function leave(): Promise<void> {
    const here = screen();
    await api<void>(`${path}/sair`, { method: "POST" });
    if (here()) router.replace("/");
  }

  return (
    <main className={PAGE_WIDE}>
      <PageHeader
        title={challengeName(card.topic, card.owner_nickname, card.duration)}
        back={{ href: "/", label: "Início" }}
      >
        <p className="text-muted-foreground">{phaseText(card)}</p>
        {isRunning(card) ? (
          <Thread day={card.day} duration={card.duration} />
        ) : null}
      </PageHeader>

      {error ? <Aviso error={error} onRetry={() => void reload()} /> : null}

      <div className={COLUMNS}>
        <div className={COLUMN}>
          {card.phase === "encerrado" ? (
            <Fim view={data} reload={reload} />
          ) : null}

          {data.release_code !== null ? (
            <p className={PANEL}>
              Esse desafio vai até 10 pessoas e custa R$ 29,90. Combine o Pix
              com quem convidou você para o teste e informe o código{" "}
              <strong className="font-mono break-all">
                {data.release_code}
              </strong>
              .
            </p>
          ) : null}

          {card.phase !== "encerrado" && data.group_total !== null ? (
            <Total total={data.group_total} goal={data.group_goal} />
          ) : null}

          <Marcar view={data} change={change} />

          <RoomEntry challengeId={card.id} />

          {data.is_owner && card.phase === "aguardando" ? (
            <p className="text-sm text-muted-foreground">
              O link de convite aparece aqui depois que o desafio for liberado.
            </p>
          ) : null}
          {data.is_owner && linkOpen ? (
            invite.url !== null ? (
              <Convite url={invite.url} />
            ) : invite.error ? (
              <Aviso error={invite.error} onRetry={() => void invite.load()} />
            ) : null
          ) : null}

          <CartaoDesafio
            challengeId={card.id}
            finished={card.phase === "encerrado"}
          />
        </div>
        <div className={COLUMN}>
          <Placar rows={data.board} />

          <Feed
            items={data.feed}
            topic={card.topic}
            today={data.today}
            me={me}
            onClap={(markId, on) =>
              change(
                {
                  apply: (current) => withClap(current, markId, on),
                  revert: (current) => withClap(current, markId, !on),
                },
                () =>
                  api<void>(`${path}/reacoes`, {
                    method: "POST",
                    body: { mark_id: markId, on },
                  }),
              )
            }
          />

          {data.is_owner ? (
            <Conduzir
              members={data.member_nicknames.filter(
                (nickname) => nickname !== me,
              )}
              canRotate={linkOpen}
              onRotate={rotate}
              onRemove={remove}
            />
          ) : null}

          <div className="self-start">
            <Confirmacao
              label="Sair do desafio"
              title="Sair do desafio?"
              description="Seus pontos, marcações e palmas saem do grupo."
              confirm="Sair"
              onConfirm={leave}
            />
          </div>
        </div>
      </div>
    </main>
  );
}
