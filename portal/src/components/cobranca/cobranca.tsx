"use client";

import {
  useCallback,
  useEffect,
  useLayoutEffect,
  useRef,
  useState,
  type FormEvent,
  type ReactNode,
} from "react";

import { Aviso, PANEL, TOUCH, useTapGuard } from "@/components/desafio/comum";
import { asApiError } from "@/components/desafio/use-consulta";
import { useScreen } from "@/components/navegacao";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { api } from "@/lib/api/cliente";
import type { ApiError } from "@/lib/api/erros";
import type { Charge } from "@/lib/api/tipos";
import {
  CHARGE_TEXTS,
  chargeNotice,
  DOCUMENT_INVALID,
  nextView,
  priceText,
  type ChargeView,
} from "@/lib/cobranca/cobranca";
import { parseDocument } from "@/lib/cobranca/documento";
import { startPolling } from "@/lib/desafio/atualizacao";
import { redirectIfExpired } from "@/lib/sessao";

import { Pix } from "./pix";

/** Cada consulta vai ao provedor: sem pressa. */
const EVERY_MS = 15_000;

/** A liberação combinada à mão, que continua valendo. */
function Manual({ code }: { code: string }): ReactNode {
  return (
    <p className={PANEL}>
      Esse desafio vai até 10 pessoas e custa R$ 29,90. Combine o Pix com quem
      convidou você para o teste e informe o código{" "}
      <strong className="font-mono break-all">{code}</strong>.
    </p>
  );
}

/**
 * Cobrança por Pix, só para o dono. `code` é o código de liberação e fica nulo
 * depois de liberado. Com a cobrança desligada (404), sobra o texto manual.
 */
export function Cobranca({
  challengeId,
  code,
  onRelease,
}: {
  challengeId: string;
  code: string | null;
  /** Relê o desafio. */
  onRelease: () => Promise<void>;
}): ReactNode {
  const path = `/desafios/${challengeId}/cobranca`;
  const screen = useScreen();
  const guard = useTapGuard();
  const [off, setOff] = useState(false);
  const [view, setView] = useState<ChargeView | null>(null);
  const [loadError, setLoadError] = useState<ApiError | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [sending, setSending] = useState(false);
  const [checked, setChecked] = useState(false);
  const [documentText, setDocumentText] = useState("");
  const [invalid, setInvalid] = useState(false);
  // Uma resposta de consulta antiga, ou durante um envio, é ignorada.
  const version = useRef(0);
  const writing = useRef(false);
  const heading = useRef<HTMLHeadingElement>(null);
  const section = useRef<HTMLElement>(null);
  const focused = useRef(false);

  const state = view?.charge.state;

  const show = useCallback((charge: Charge): void => {
    const now = Date.now();
    setView((previous) => nextView(previous, charge, now));
    if (charge.state !== "open") setChecked(false);
  }, []);

  const load = useCallback(async (): Promise<void> => {
    const startedAt = ++version.current;
    const here = screen();
    const stale = (): boolean =>
      !here() || startedAt !== version.current || writing.current;
    try {
      const charge = await api<Charge>(path);
      if (stale()) return;
      show(charge);
      setLoadError(null);
    } catch (caught) {
      if (stale() || redirectIfExpired(caught)) return;
      const problem = asApiError(caught);
      if (problem.status === 404) setOff(true);
      else setLoadError(problem);
    }
  }, [path, screen, show]);

  // Consulta até saber o estado e, depois, só enquanto houver Pix aberto.
  const watching =
    !off && (state === "open" || (view === null && code !== null));
  useEffect(
    () => (watching ? startPolling(load, EVERY_MS) : undefined),
    [watching, load],
  );

  // Liberado com Pix aberto: confere já se foi este pagamento.
  const settling = code === null && state === "open";
  useEffect(() => {
    if (settling) void Promise.resolve().then(load);
  }, [settling, load]);

  useEffect(() => {
    if (state === "paid") void onRelease();
  }, [state, onRelease]);

  // A tela fica guardada pelo Next: o documento não fica na memória.
  useLayoutEffect(
    () => () => {
      // Envio sem resposta vista: a volta consulta de novo.
      if (writing.current) setView(null);
      writing.current = false;
      setSending(false);
      setDocumentText("");
      setInvalid(false);
      setError(null);
    },
    [],
  );

  // O botão que tinha o foco pode sumir quando o estado muda.
  useLayoutEffect(() => {
    if (focused.current && !section.current?.contains(document.activeElement)) {
      heading.current?.focus();
    }
  }, [state]);

  /** Um envio por vez. */
  async function send(
    request: () => Promise<Charge>,
    apply: (charge: Charge) => void,
  ): Promise<void> {
    if (writing.current) return;
    writing.current = true;
    version.current += 1;
    const here = screen();
    setSending(true);
    setError(null);
    try {
      const charge = await request();
      if (!here()) return;
      show(charge);
      apply(charge);
    } catch (caught) {
      if (!here() || redirectIfExpired(caught)) return;
      const problem = asApiError(caught);
      if (problem.status === 404) setOff(true);
      else if (problem.code === "ja_liberado") void onRelease();
      else if (problem.code === "documento_invalido") setInvalid(true);
      else setError(problem);
    } finally {
      if (here()) {
        writing.current = false;
        setSending(false);
      }
    }
  }

  function generate(event: FormEvent): void {
    event.preventDefault();
    const number = parseDocument(documentText);
    if (number === null) {
      setInvalid(true);
      return;
    }
    void send(
      () => api<Charge>(path, { method: "POST", body: { document: number } }),
      () => setDocumentText(""),
    );
  }

  function check(): void {
    setChecked(false);
    void send(
      () => api<Charge>(`${path}/conferir`, { method: "POST" }),
      (charge) => setChecked(charge.state === "open"),
    );
  }

  if (off || view === null) {
    if (code === null) return null;
    return (
      <>
        <Manual code={code} />
        {!off && loadError ? (
          <Aviso
            error={loadError}
            texts={CHARGE_TEXTS}
            onRetry={() => guard(() => void load())}
          />
        ) : null}
      </>
    );
  }

  const { charge } = view;
  // Liberado por outro caminho: não há mais o que cobrar.
  if (code === null && charge.state === "none") return null;

  const notice = settling
    ? "Conferindo o pagamento…"
    : chargeNotice(view, checked);
  const payable =
    code !== null && (charge.state === "none" || charge.state === "open");

  return (
    <>
      <section
        ref={section}
        aria-labelledby="charge-title"
        aria-busy={sending}
        className={`${PANEL} flex flex-col gap-3`}
        onFocus={() => {
          focused.current = true;
        }}
        onBlur={(event) => {
          const next = event.relatedTarget;
          if (next !== null && !event.currentTarget.contains(next)) {
            focused.current = false;
          }
        }}
      >
        <h2
          ref={heading}
          id="charge-title"
          tabIndex={-1}
          className="rounded-lg text-lg outline-none focus-visible:ring-3 focus-visible:ring-ring"
        >
          Liberar o desafio
        </h2>
        {payable ? (
          <p>
            Para até 10 pessoas:{" "}
            <strong className="whitespace-nowrap">
              {priceText(charge.amount_cents)}
            </strong>
            , por Pix.
          </p>
        ) : null}
        <p role="status" className={notice ? "font-medium" : "sr-only"}>
          {notice}
        </p>

        {payable && charge.state === "none" ? (
          <form onSubmit={generate} noValidate className="flex flex-col gap-2">
            <label htmlFor="charge-document" className="font-medium">
              CPF ou CNPJ de quem paga
            </label>
            <Input
              id="charge-document"
              autoComplete="off"
              autoCapitalize="characters"
              spellCheck={false}
              maxLength={18}
              readOnly={sending}
              aria-invalid={invalid}
              aria-describedby={
                invalid
                  ? "charge-document-error charge-document-help"
                  : "charge-document-help"
              }
              value={documentText}
              onChange={(event) => {
                setDocumentText(event.target.value);
                setInvalid(false);
              }}
            />
            {invalid ? (
              <p
                id="charge-document-error"
                role="alert"
                className="text-sm text-destructive"
              >
                {DOCUMENT_INVALID}
              </p>
            ) : null}
            <p
              id="charge-document-help"
              className="text-sm text-muted-foreground"
            >
              O número vai, com seu e-mail, ao provedor de pagamento. A Tehia
              não guarda o CPF nem o CNPJ.
            </p>
            {error ? <Aviso error={error} texts={CHARGE_TEXTS} /> : null}
            <Button
              type="submit"
              size="lg"
              disabled={sending}
              focusableWhenDisabled
            >
              {sending ? "Gerando…" : error ? "Tentar de novo" : "Gerar Pix"}
            </Button>
          </form>
        ) : null}

        {payable && charge.state === "open" ? (
          <>
            <Pix charge={charge} />
            {error ? (
              <Aviso
                error={error}
                texts={CHARGE_TEXTS}
                onRetry={() => guard(check)}
              />
            ) : null}
            <Button
              variant="outline"
              className={TOUCH}
              disabled={sending}
              focusableWhenDisabled
              onClick={() => guard(check)}
            >
              {sending ? "Conferindo…" : "Já paguei"}
            </Button>
          </>
        ) : null}
      </section>
      {error && payable ? <Manual code={code} /> : null}
    </>
  );
}
