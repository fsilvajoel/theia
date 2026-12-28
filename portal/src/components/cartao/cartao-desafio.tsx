"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { Aviso, PANEL, useAction } from "@/components/desafio/comum";
import { asApiError } from "@/components/desafio/use-consulta";
import { api } from "@/lib/api/cliente";
import type { ApiError } from "@/lib/api/erros";
import type { ShareCardInfo } from "@/lib/api/tipos";
import { infoPath } from "@/lib/cartao/opcoes";
import { shortDate } from "@/lib/desafio/datas";
import { redirectIfExpired } from "@/lib/sessao";

import { Interruptor } from "./interruptor";
import { Previa } from "./previa";

/** Cartão da retrospectiva. Some quando a API responde 404 (desligado). */
export function CartaoDesafio({
  challengeId,
  finished,
}: {
  challengeId: string;
  finished: boolean;
}) {
  const [info, setInfo] = useState<ShareCardInfo | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [gone, setGone] = useState(false);
  /** Muda a cada autorização: descarta as imagens guardadas. */
  const [version, setVersion] = useState(0);
  const reading = useRef(0);
  const { busy, run, feedback } = useAction();
  const hide = useCallback(() => setGone(true), []);

  const load = useCallback(async (): Promise<void> => {
    const startedAt = ++reading.current;
    try {
      const fresh = await api<ShareCardInfo>(
        infoPath(challengeId, { points: false, nickname: false }),
      );
      if (startedAt !== reading.current) return;
      setInfo(fresh);
      setError(null);
    } catch (caught) {
      if (startedAt !== reading.current || redirectIfExpired(caught)) return;
      const problem = asApiError(caught);
      if (problem.status === 404) setGone(true);
      else setError(problem);
    }
  }, [challengeId]);

  // Relê quando o desafio encerra com a tela aberta.
  useEffect(() => {
    void Promise.resolve().then(load);
  }, [load, finished]);

  function authorize(on: boolean): void {
    void run(async () => {
      reading.current += 1;
      try {
        await api<void>(`/desafios/${challengeId}/cartao/autorizar`, {
          method: "POST",
          body: { on },
        });
        setInfo((current) => current && { ...current, authorized: on });
      } catch (caught) {
        if (asApiError(caught).status === 404) setGone(true);
        // Sem saber se gravou: relê.
        void load();
        throw caught;
      } finally {
        setVersion((current) => current + 1);
      }
    });
  }

  if (gone || (info === null && error === null)) return null;

  return (
    <section aria-labelledby="cartao" className={`${PANEL} flex flex-col gap-3`}>
      <h2 id="cartao" className="text-lg">
        Cartão do desafio
      </h2>
      {error ? <Aviso error={error} onRetry={() => void load()} /> : null}
      {info ? (
        <>
          <div>
            <Interruptor
              label="Posso aparecer no cartão"
              checked={info.authorized}
              busy={busy}
              describedBy="cartao-aviso"
              onChange={authorize}
            />
            <p id="cartao-aviso" className="text-sm text-muted-foreground">
              Seu apelido pode sair na imagem que o grupo compartilha. Imagem já
              baixada não é recolhida.
            </p>
            {feedback}
          </div>
          {info.available ? (
            busy ? null : (
              <Previa key={version} challengeId={challengeId} onGone={hide} />
            )
          ) : finished ? (
            <p className="text-muted-foreground">
              O cartão sai a partir de {shortDate(info.available_from)}.
            </p>
          ) : null}
        </>
      ) : null}
    </section>
  );
}
