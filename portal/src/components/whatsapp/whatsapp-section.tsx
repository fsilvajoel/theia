"use client";

import {
  useCallback,
  useEffect,
  useLayoutEffect,
  useRef,
  useState,
  type ReactNode,
} from "react";

import { PANEL, useTapGuard } from "@/components/desafio/comum";
import { useScreen } from "@/components/navegacao";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api/cliente";
import { ApiError } from "@/lib/api/erros";
import type { LinkCode, WhatsappStatus } from "@/lib/api/tipos";
import { startPolling } from "@/lib/desafio/atualizacao";
import { redirectIfExpired } from "@/lib/sessao";
import {
  actionErrorText,
  announcement,
  PAIR_CHANGED,
  pairChanged,
  pendingFromCode,
  viewOf,
  type LinkPair,
} from "@/lib/whatsapp";

import { CodeMessage } from "./code-message";
import { ConfirmDialog } from "./confirm-dialog";

const EVERY_MS = 4_000;
const IDLE_MS = 60_000;

type Load = "loading" | "ready" | "failed" | "off";

/** Seção "WhatsApp" da tela Conta. Some quando a função está desligada. */
export function WhatsappSection(): ReactNode {
  const screen = useScreen();
  const guard = useTapGuard();
  const [load, setLoad] = useState<Load>("loading");
  const [status, setStatus] = useState<WhatsappStatus | null>(null);
  const [code, setCode] = useState<LinkCode | null>(null);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [dialog, setDialog] = useState<"confirm" | "unlink" | null>(null);
  // O par congelado ao abrir o diálogo de confirmação: é o que vai no envio.
  const [shown, setShown] = useState<LinkPair | null>(null);
  // Uma resposta de consulta antiga, ou durante um envio, é ignorada.
  const version = useRef(0);
  const writing = useRef(false);
  const heading = useRef<HTMLHeadingElement>(null);
  const section = useRef<HTMLElement>(null);
  const focused = useRef(false);

  const refresh = useCallback(async (): Promise<void> => {
    const startedAt = ++version.current;
    const here = screen();
    const stale = (): boolean =>
      !here() || startedAt !== version.current || writing.current;
    try {
      const fresh = await api<WhatsappStatus>("/whatsapp");
      if (stale()) return;
      setStatus(fresh);
      setLoad("ready");
    } catch (failure) {
      if (stale() || redirectIfExpired(failure)) return;
      if (failure instanceof ApiError && failure.status === 404) {
        setLoad("off");
        return;
      }
      // Com a tela já montada, a próxima consulta tenta de novo.
      setLoad((current) => (current === "ready" ? current : "failed"));
    }
  }, [screen]);

  // Esperando um passo, consulta a cada poucos segundos; fora disso, raramente.
  const waiting = status !== null && status.pending !== null;
  const off = load === "off";
  useEffect(
    () =>
      off ? undefined : startPolling(refresh, waiting ? EVERY_MS : IDLE_MS),
    [off, waiting, refresh],
  );

  // A tela fica guardada pelo Next: nada volta aberto nem travado.
  useLayoutEffect(
    () => () => {
      writing.current = false;
      setSending(false);
      setDialog(null);
      setError(null);
    },
    [],
  );

  const view = status === null ? null : viewOf(status, code);
  const kind = view?.kind;

  // A consulta trouxe outro pedido com o diálogo aberto: fecha e avisa.
  if (dialog === "confirm" && !sending && shown && pairChanged(shown, view)) {
    setDialog(null);
    setError(PAIR_CHANGED);
  }

  // O botão que tinha o foco pode sumir quando o estado muda.
  useLayoutEffect(() => {
    if (focused.current && !section.current?.contains(document.activeElement)) {
      heading.current?.focus();
    }
  }, [kind]);

  /** Um envio por vez; `apply` roda só se a pessoa continua na tela. */
  async function send<T>(
    request: () => Promise<T>,
    apply: (result: T) => void,
  ): Promise<void> {
    if (writing.current) return;
    writing.current = true;
    version.current += 1;
    const here = screen();
    setSending(true);
    setError(null);
    try {
      const result = await request();
      if (!here()) return;
      writing.current = false;
      setSending(false);
      apply(result);
    } catch (failure) {
      if (!here() || redirectIfExpired(failure)) return;
      writing.current = false;
      setSending(false);
      setError(actionErrorText(failure));
      // Recusa do servidor: o que está na tela ficou velho.
      if (failure instanceof ApiError && failure.status === 409) {
        setDialog(null);
        void refresh();
      }
    }
  }

  function issueCode(): void {
    void send(
      () => api<LinkCode>("/whatsapp/codigo", { method: "POST" }),
      (issued) => {
        setCode(issued);
        setStatus(pendingFromCode(issued));
      },
    );
  }

  function cancel(): void {
    void send(
      () => api<void>("/whatsapp/cancelar", { method: "POST" }),
      () => {
        setCode(null);
        setStatus({ linked: false, phone_suffix: null, pending: null });
      },
    );
  }

  function confirm(pair: LinkPair): void {
    void send(
      () =>
        api<void>("/whatsapp/confirmar", {
          method: "POST",
          body: { expires_at: pair.expiresAt },
        }),
      () => {
        // Continua travado até a carga completa: a conta pode ter mudado, e
        // uma consulta em voo com o id antigo levaria a Entrar.
        writing.current = true;
        setSending(true);
        window.location.reload();
      },
    );
  }

  function unlink(): void {
    void send(
      () => api<void>("/whatsapp/desligar", { method: "POST" }),
      () => {
        setDialog(null);
        setCode(null);
        setStatus({ linked: false, phone_suffix: null, pending: null });
      },
    );
  }

  function toggle(name: "confirm" | "unlink", open: boolean): void {
    // Durante o envio não há o que cancelar: o pedido já saiu.
    if (writing.current) return;
    setError(null);
    setShown(open && name === "confirm" && view?.kind === "waiting_web" ? view : null);
    setDialog(open ? name : null);
  }

  if (load === "loading" || load === "off") {
    return null;
  }

  const cancelButton = (
    <Button
      variant="ghost"
      disabled={sending}
      focusableWhenDisabled
      onClick={() => guard(cancel)}
    >
      Cancelar
    </Button>
  );

  return (
    <section
      ref={section}
      aria-labelledby="whatsapp-title"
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
        id="whatsapp-title"
        tabIndex={-1}
        className="rounded-lg text-lg outline-none focus-visible:ring-3 focus-visible:ring-ring"
      >
        WhatsApp
      </h2>
      <p role="status" className="sr-only">
        {view ? announcement(view) : ""}
      </p>

      {view === null && (
        <>
          <p role="alert" className="text-sm text-destructive">
            Não deu para ver o WhatsApp agora.
          </p>
          <Button variant="outline" onClick={() => guard(() => void refresh())}>
            Tentar de novo
          </Button>
        </>
      )}

      {view?.kind === "idle" && (
        <>
          <p className="text-sm text-muted-foreground">
            Ligue seu número para falar com a Tehia por lá, na mesma conta.
          </p>
          <Button
            size="lg"
            disabled={sending}
            focusableWhenDisabled
            onClick={() => guard(issueCode)}
          >
            Pedir código
          </Button>
        </>
      )}

      {view?.kind === "waiting_code" && (
        <>
          {view.code ? (
            <>
              <p>
                Mande esta mensagem para a Tehia. Depois, responda 1 à pergunta
                que vai chegar no WhatsApp.
              </p>
              <CodeMessage key={view.code.code} code={view.code} />
            </>
          ) : (
            <>
              <p>
                Falta mandar a mensagem com o código. Ele só aparece uma vez: se
                você não tem mais a mensagem, gere outro.
              </p>
              <Button
                size="lg"
                disabled={sending}
                focusableWhenDisabled
                onClick={() => guard(issueCode)}
              >
                Gerar outro código
              </Button>
            </>
          )}
          {cancelButton}
        </>
      )}

      {view?.kind === "waiting_phone" && (
        <>
          <p>A mensagem chegou. Agora responda 1 no WhatsApp.</p>
          {cancelButton}
        </>
      )}

      {view?.kind === "waiting_web" && (
        <>
          <p className="font-medium">Número terminado em {view.suffix}</p>
          {view.merges && (
            <p className="rounded-xl bg-secondary p-3 text-secondary-foreground">
              Esse número já tem uma conta na Tehia. As duas contas viram uma
              só, e fica a do WhatsApp. Juntar não tem volta.
            </p>
          )}
          <p className="text-sm text-muted-foreground">
            Só confirme se foi você que mandou o código.
          </p>
          <ConfirmDialog
            open={dialog === "confirm"}
            onOpenChange={(open) => toggle("confirm", open)}
            trigger="Confirmar"
            title={`Ligar o número terminado em ${(shown ?? view).suffix ?? ""}?`}
            description={
              (shown ?? view).merges
                ? "As duas contas viram uma só, e fica a do WhatsApp. Não dá para desfazer."
                : "Quem usa esse número passa a falar com a Tehia nesta conta."
            }
            action={
              (shown ?? view).merges ? "Juntar as contas" : "Ligar o número"
            }
            sending={sending}
            error={error}
            onConfirm={() => guard(() => shown && confirm(shown))}
          />
          {cancelButton}
        </>
      )}

      {view?.kind === "linked" && (
        <>
          <p>
            {view.suffix
              ? `Ligado ao número terminado em ${view.suffix}.`
              : "Seu número está ligado."}
          </p>
          <p className="text-sm text-muted-foreground">
            Muse, o assistente da Meta: se a função estiver ativa, mande MUSE
            para a Tehia e você recebe um código para ligar a conta do Muse, com
            um aceite à parte. MUSE SAIR desliga.
          </p>
          <ConfirmDialog
            open={dialog === "unlink"}
            onOpenChange={(open) => toggle("unlink", open)}
            trigger="Desligar o WhatsApp"
            title="Desligar o WhatsApp?"
            description="Sua conta continua com o e-mail e os dados. Os lembretes no WhatsApp param, e o Muse é desligado junto."
            action="Desligar"
            destructive
            sending={sending}
            error={error}
            onConfirm={() => guard(unlink)}
          />
        </>
      )}

      {error && dialog === null && (
        <p role="alert" className="text-sm text-destructive">
          {error}
        </p>
      )}
    </section>
  );
}
