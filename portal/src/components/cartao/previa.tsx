"use client";

import { useEffect, useState } from "react";

import { Aviso, TOUCH } from "@/components/desafio/comum";
import { asApiError } from "@/components/desafio/use-consulta";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api/cliente";
import { ApiError } from "@/lib/api/erros";
import type { CardFormat, ShareCardInfo } from "@/lib/api/tipos";
import { canShareFile, isShareCancel } from "@/lib/cartao/compartilhar";
import { fetchCardImage } from "@/lib/cartao/imagem";
import { CardMemory } from "@/lib/cartao/memoria";
import {
  cardKey,
  imagePath,
  infoPath,
  type CardOptions,
} from "@/lib/cartao/opcoes";
import { redirectIfExpired } from "@/lib/sessao";

import { Interruptor } from "./interruptor";

/** Espera quem ainda está escolhendo, para não gastar o limite de pedidos. */
const SETTLE_MS = 400;

const TEXTS = { 429: "Muitas imagens seguidas. Espere alguns minutos." };

const FORMATS: readonly { value: CardFormat; label: string }[] = [
  { value: "alto", label: "Stories (alto)" },
  { value: "quadrado", label: "Conversa (quadrado)" },
];

interface Picture {
  file: File;
  url: string;
  text: string;
}

async function fetchPicture(
  challengeId: string,
  format: CardFormat,
  options: CardOptions,
): Promise<Picture> {
  const [info, blob] = await Promise.all([
    api<ShareCardInfo>(infoPath(challengeId, options)),
    fetchCardImage(imagePath(challengeId, format, options)),
  ]);
  if (info.text === null) throw new ApiError(409, "ainda_nao");
  const file = new File([blob], `tehia-cartao-${format}.png`, {
    type: "image/png",
  });
  return { file, url: URL.createObjectURL(file), text: info.text };
}

/**
 * Prévia, opções e envio. Monte de novo (`key`) quando a autorização mudar: as
 * imagens guardadas são descartadas.
 */
export function Previa({
  challengeId,
  onGone,
}: {
  challengeId: string;
  onGone: () => void;
}) {
  const [format, setFormat] = useState<CardFormat>("alto");
  const [points, setPoints] = useState(false);
  const [nickname, setNickname] = useState(false);
  const [memory] = useState(
    () =>
      new CardMemory<Picture>((picture) => URL.revokeObjectURL(picture.url)),
  );
  const [loaded, setLoaded] = useState<{ key: string; picture: Picture } | null>(
    null,
  );
  const [failure, setFailure] = useState<{
    key: string;
    error: ApiError;
  } | null>(null);
  const [attempt, setAttempt] = useState(0);

  const key = cardKey(format, { points, nickname });
  const picture = loaded?.key === key ? loaded.picture : null;
  const error = failure?.key === key ? failure.error : null;

  useEffect(() => () => memory.clear(), [memory]);

  useEffect(() => {
    let stale = false;
    const timer = setTimeout(
      () => {
        memory
          .load(key, () =>
            fetchPicture(challengeId, format, { points, nickname }),
          )
          .then((fresh) => {
            if (stale || fresh === null) return;
            setLoaded({ key, picture: fresh });
            setFailure(null);
          })
          .catch((caught: unknown) => {
            if (stale || redirectIfExpired(caught)) return;
            const problem = asApiError(caught);
            if (problem.status === 404) onGone();
            else setFailure({ key, error: problem });
          });
      },
      memory.get(key) ? 0 : SETTLE_MS,
    );
    return () => {
      stale = true;
      clearTimeout(timer);
    };
  }, [memory, key, challengeId, format, points, nickname, attempt, onGone]);

  const tall = format === "alto";

  return (
    <div className="flex flex-col gap-3">
      <fieldset className="flex flex-wrap gap-x-4">
        <legend className="font-medium">Formato</legend>
        {FORMATS.map(({ value, label }) => (
          <label key={value} className="flex min-h-11 items-center gap-2">
            <input
              type="radio"
              name="formato-cartao"
              className="size-5 accent-primary"
              checked={format === value}
              onChange={() => setFormat(value)}
            />
            {label}
          </label>
        ))}
      </fieldset>
      <Interruptor
        label="Mostrar meus dias"
        checked={points}
        onChange={setPoints}
      />
      <Interruptor
        label="Mostrar meu apelido"
        checked={nickname}
        onChange={setNickname}
      />

      <div
        className={`mx-auto flex w-full items-center justify-center overflow-hidden rounded-xl bg-secondary ${tall ? "aspect-[9/16] max-w-56" : "aspect-square max-w-72"}`}
      >
        {picture ? (
          // eslint-disable-next-line @next/next/no-img-element -- blob local, sem otimização.
          <img src={picture.url} alt={picture.text} className="size-full" />
        ) : null}
      </div>
      <p
        role="status"
        className={
          picture || error
            ? "sr-only"
            : "text-center text-sm text-muted-foreground"
        }
      >
        {picture ? "Prévia pronta." : error ? "" : "Gerando a imagem…"}
      </p>

      {error ? (
        <Aviso
          error={error}
          texts={TEXTS}
          onRetry={() => {
            setFailure(null);
            setAttempt((current) => current + 1);
          }}
        />
      ) : null}
      {picture ? <Envio key={key} picture={picture} /> : null}
    </div>
  );
}

/** Compartilhar pelo aparelho ou, sem suporte, baixar e copiar. */
function Envio({ picture }: { picture: Picture }) {
  const [shareFailed, setShareFailed] = useState(false);
  const [copied, setCopied] = useState<boolean | null>(null);
  const canShare = canShareFile(navigator, picture.file);

  function share(): void {
    setShareFailed(false);
    // Sem `await` antes: o Safari só aceita logo após o toque.
    navigator
      .share({ files: [picture.file], text: picture.text })
      .catch((caught: unknown) => {
        if (!isShareCancel(caught)) setShareFailed(true);
      });
  }

  async function copy(): Promise<void> {
    try {
      await navigator.clipboard.writeText(picture.text);
      setCopied(true);
    } catch {
      setCopied(false);
    }
  }

  return (
    <div className="flex flex-col gap-2">
      {canShare ? (
        <Button className={TOUCH} onClick={share}>
          Compartilhar
        </Button>
      ) : null}
      {shareFailed ? (
        <p role="alert" className="text-sm text-destructive">
          Não deu para compartilhar. Dá para baixar a imagem.
        </p>
      ) : null}
      {!canShare || shareFailed ? (
        <div className="flex flex-wrap gap-2">
          <a
            href={picture.url}
            download={picture.file.name}
            className="inline-flex min-h-11 flex-1 items-center justify-center rounded-lg bg-primary px-3 text-center text-base font-medium text-primary-foreground outline-none hover:bg-primary/90 focus-visible:ring-3 focus-visible:ring-ring/50"
          >
            Baixar imagem
          </a>
          <Button
            variant="outline"
            className={`${TOUCH} flex-1`}
            onClick={() => void copy()}
          >
            Copiar texto
          </Button>
        </div>
      ) : null}
      <p
        role="status"
        className={
          copied === null ? "sr-only" : "text-sm text-muted-foreground"
        }
      >
        {copied === null
          ? ""
          : copied
            ? "Texto copiado."
            : "Não deu para copiar. Selecione o texto abaixo."}
      </p>
      {copied === false ? (
        <p className="text-sm break-words select-all">{picture.text}</p>
      ) : null}
    </div>
  );
}
