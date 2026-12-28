"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useScreen } from "@/components/navegacao";
import { api } from "@/lib/api/cliente";
import type { ApiError } from "@/lib/api/erros";
import type { ChallengeView, CompletionResult } from "@/lib/api/tipos";
import { addDays } from "@/lib/desafio/datas";
import { markedOn, myNickname, withClap, withMark } from "@/lib/desafio/marcacao";
import { challengeName, markLabel } from "@/lib/desafio/textos";
import { redirectIfExpired } from "@/lib/sessao";

import { isRunning, phaseText } from "./cartao";
import {
  Aviso,
  NaoEncontrado,
  PAGE,
  PANEL,
  PRIMARY_LINK,
  TEXT_LINK,
  TOUCH,
  useAction,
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

/** Um nó por dia do calendário do desafio, ligados por um fio. */
function Fio({ day, duration }: { day: number; duration: number }) {
  return (
    <div aria-hidden className="relative flex justify-between py-1">
      <span className="absolute inset-x-1 top-1/2 h-px bg-border" />
      {Array.from({ length: duration }, (_, index) => (
        <span
          key={index}
          className={`relative size-2 rounded-full ${
            index + 1 === day
              ? "scale-150 bg-chart-2"
              : index + 1 < day
                ? "bg-primary"
                : "bg-border"
          }`}
        />
      ))}
    </div>
  );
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
      {!isRunning(card) ? null : card.marked_today ? (
        <div className="flex items-center justify-between gap-3">
          <p className="font-medium text-primary">✓ Hoje está marcado</p>
          <Button
            variant="link"
            className={TEXT_LINK}
            disabled={busy}
            aria-label="Desfazer a marcação de hoje"
            onClick={() => set(today, false)}
          >
            Desfazer
          </Button>
        </div>
      ) : (
        <Button
          className="min-h-14 w-full text-lg"
          disabled={busy}
          onClick={() => set(today, true)}
        >
          {markLabel(card.topic)}
        </Button>
      )}
      {markedOn(view, yesterday) ? (
        <Button
          variant="link"
          className={`${TEXT_LINK} self-start`}
          disabled={busy}
          onClick={() => set(yesterday, false)}
        >
          Desfazer ontem
        </Button>
      ) : view.can_mark_yesterday ? (
        <Button
          variant="link"
          className={`${TEXT_LINK} self-start`}
          disabled={busy}
          onClick={() => set(yesterday, true)}
        >
          Marcar ontem
        </Button>
      ) : null}
      {feedback}
      {festa}
    </div>
  );
}

function Fim({ view }: { view: ChallengeView }) {
  const router = useRouter();
  const screen = useScreen();
  const [startsOn, setStartsOn] = useState(view.today);
  const { busy, run, feedback } = useAction();

  function joinNext(): void {
    void run(async () => {
      const here = screen();
      const next = await api<{ id: string }>(
        `/desafios/${view.card.id}/proxima`,
        { method: "POST" },
      );
      if (here()) router.push(`/desafios/${next.id}`);
    });
  }

  function repeat(event: FormEvent): void {
    event.preventDefault();
    void run(async () => {
      const here = screen();
      const next = await api<{ id: string }>(
        `/desafios/${view.card.id}/repetir`,
        { method: "POST", body: { starts_on: startsOn } },
      );
      if (here()) router.push(`/desafios/${next.id}`);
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
        view.is_owner ? (
          <Link href={`/desafios/${view.next_id}`} className={PRIMARY_LINK}>
            Ver a próxima rodada
          </Link>
        ) : (
          <Button className={TOUCH} disabled={busy} onClick={joinNext}>
            Entrar na próxima rodada
          </Button>
        )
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
  const invite = useInvite(`${path}/convite`, entryOpen && data.is_owner);

  if (data === null) {
    return (
      <main className={PAGE}>
        {error?.status === 404 ? (
          <NaoEncontrado />
        ) : error ? (
          <Aviso error={error} onRetry={() => void reload()} />
        ) : (
          <p className="text-muted-foreground">Carregando…</p>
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
    await Promise.all([reload(), entryOpen ? invite.load() : null]);
  }

  async function leave(): Promise<void> {
    const here = screen();
    await api<void>(`${path}/sair`, { method: "POST" });
    if (here()) router.replace("/");
  }

  return (
    <main className={PAGE}>
      <Link href="/" className={`${TEXT_LINK} self-start`}>
        ← Início
      </Link>
      <header className="flex flex-col gap-2">
        <h1 className="text-2xl leading-tight">
          {challengeName(card.topic, card.owner_nickname, card.duration)}
        </h1>
        <p className="text-muted-foreground">{phaseText(card)}</p>
        {isRunning(card) ? (
          <Fio day={card.day} duration={card.duration} />
        ) : null}
      </header>

      {error ? <Aviso error={error} onRetry={() => void reload()} /> : null}

      {card.phase === "encerrado" ? <Fim view={data} /> : null}

      {data.release_code !== null ? (
        <p className={PANEL}>
          Esse desafio vai até 10 pessoas e custa R$ 29,90. Combine o Pix com
          quem convidou você para o teste e informe o código{" "}
          <strong className="font-mono break-all">{data.release_code}</strong>.
        </p>
      ) : null}

      {card.phase !== "encerrado" && data.group_total !== null ? (
        <Total total={data.group_total} goal={data.group_goal} />
      ) : null}

      <Marcar view={data} change={change} />

      {data.is_owner && entryOpen ? (
        invite.url !== null ? (
          <>
            {card.phase === "aguardando" ? (
              <p className="text-sm text-muted-foreground">
                O link passa a valer depois da liberação.
              </p>
            ) : null}
            <Convite url={invite.url} />
          </>
        ) : invite.error ? (
          <Aviso error={invite.error} onRetry={() => void invite.load()} />
        ) : null
      ) : null}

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
          members={data.member_nicknames.filter((nickname) => nickname !== me)}
          canRotate={entryOpen}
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
    </main>
  );
}
