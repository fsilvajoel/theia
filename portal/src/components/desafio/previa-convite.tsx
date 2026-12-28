"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";

import { useScreen } from "@/components/navegacao";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api/cliente";
import type { ApiError } from "@/lib/api/erros";
import type { InvitePreview, Me } from "@/lib/api/tipos";
import { shortDate } from "@/lib/desafio/datas";
import { challengeName } from "@/lib/desafio/textos";
import { destinationFor, redirectIfExpired } from "@/lib/sessao";

import { Aviso, PANEL, PRIMARY_LINK, TEXT_LINK } from "./comum";
import { asApiError } from "./use-consulta";

const CLOSED_TEXTS: Readonly<Record<string, string>> = {
  lotado: "Esse grupo já está completo. Que tal criar o seu?",
  entrada_encerrada:
    "A entrada desse desafio já fechou. Que tal criar o seu?",
};

async function currentUser(): Promise<Me | null> {
  try {
    return await api<Me>("/eu");
  } catch (caught) {
    if (asApiError(caught).status === 401) return null;
    throw caught;
  }
}

export function PreviaConvite() {
  const { token } = useParams<{ token: string }>();
  return <Previa key={token} token={token} />;
}

function Previa({ token }: { token: string }) {
  const router = useRouter();
  const screen = useScreen();
  const [preview, setPreview] = useState<InvitePreview | null>(null);
  const [previewError, setPreviewError] = useState<ApiError | null>(null);
  const [joinError, setJoinError] = useState<ApiError | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async (): Promise<void> => {
    const here = screen();
    try {
      const found = await api<InvitePreview>("/convite/previa", {
        method: "POST",
        body: { token },
      });
      if (!here()) return;
      setPreview(found);
      setPreviewError(null);
    } catch (caught) {
      if (here()) setPreviewError(asApiError(caught));
    }
  }, [token, screen]);

  useEffect(() => {
    void Promise.resolve().then(load);
  }, [load]);

  async function join(): Promise<void> {
    const path = `/convite/${token}`;
    const here = screen();
    setBusy(true);
    setJoinError(null);
    try {
      const destination = destinationFor(await currentUser(), path);
      if (!here()) return;
      if (destination !== null) {
        router.push(destination);
        return;
      }
      const { id } = await api<{ id: string }>("/convite/entrar", {
        method: "POST",
        body: { token },
      });
      if (here()) router.push(`/desafios/${id}`);
    } catch (caught) {
      if (!redirectIfExpired(caught) && here()) {
        setJoinError(asApiError(caught));
      }
    } finally {
      setBusy(false);
    }
  }

  if (previewError?.status === 404 || joinError?.status === 404) {
    return (
      <>
        <h1 className="text-2xl">Esse convite não vale mais</h1>
        <p className="text-muted-foreground">
          Peça um link novo a quem chamou você.
        </p>
        <Link href="/" className={TEXT_LINK}>
          Ir para o Início
        </Link>
      </>
    );
  }

  if (preview === null) {
    return previewError ? (
      <Aviso error={previewError} onRetry={() => void load()} />
    ) : (
      <p className="text-muted-foreground">Carregando…</p>
    );
  }

  const closed = joinError ? CLOSED_TEXTS[joinError.code] : undefined;

  return (
    <>
      <p className="text-lg">
        <strong>{preview.owner_nickname}</strong> chamou você para um desafio.
      </p>
      <div className={PANEL}>
        <h1 className="text-2xl leading-tight">
          {challengeName(
            preview.topic,
            preview.owner_nickname,
            preview.duration,
          )}
        </h1>
        <p className="mt-1 text-muted-foreground">
          Início: {shortDate(preview.starts_on)}
        </p>
      </div>
      <p>
        Suas tarefas pessoais nunca aparecem. Elas só ajudam o grupo a somar
        dias ativos.
      </p>
      {closed ? (
        <div role="alert" className="flex flex-col gap-3">
          <p className="font-medium">{closed}</p>
          <Link href="/desafios/novo" className={PRIMARY_LINK}>
            Criar desafio
          </Link>
        </div>
      ) : (
        <>
          {joinError ? (
            <Aviso error={joinError} onRetry={() => void join()} />
          ) : null}
          <Button
            className="min-h-14 w-full text-lg"
            disabled={busy}
            onClick={() => void join()}
          >
            Entrar no desafio
          </Button>
        </>
      )}
    </>
  );
}
